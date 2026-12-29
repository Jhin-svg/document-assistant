"""The web pages: log in, ask, see the invoices, open a PDF.

The pages contain no access rules of their own. Every request opens the database with
the visitor's login token, and the database returns only what that person may see.
"""

import re
from functools import wraps

import anthropic
import psycopg
from flask import Flask, abort, redirect, render_template, request, send_from_directory, url_for

from accounts.sessions import SESSION_LENGTH, LoginFailed, connect_as, sign_in, sign_out
from assistant.answer import NoAnswer, answer, make_client
from assistant.tools import TODAY, Sources, find_invoices, search_contracts
from database.connect import ROOT
from search.embed import OllamaError

COOKIE = "login"
MAX_QUESTION = 500
FILTERS = {"all": "All", "not_fully_paid": "Not fully paid", "overdue": "Overdue",
           "wrong_total": "Wrong total"}

app = Flask(__name__)
app.config.update(MAX_CONTENT_LENGTH=20_000,  # bytes: a form here is never bigger
                  # Refuse other host names, so a website can't point its own name at this app.
                  TRUSTED_HOSTS=["127.0.0.1", "localhost"])


@app.before_request
def refuse_forged_forms():
    """Browsers say which site a form came from. Accept only our own pages."""
    if request.method == "POST" and request.headers.get("Origin") != request.host_url.rstrip("/"):
        abort(403)


@app.after_request
def add_safety_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    if response.mimetype == "text/html":
        response.headers["Cache-Control"] = "no-store"  # the back button shows nothing after logout
        # No scripts at all, not even ours. If document text ever got through as code, it
        # still couldn't run.
        response.headers["Content-Security-Policy"] = (
            "default-src 'none'; style-src 'self'; font-src 'self'; form-action 'self'; "
            "base-uri 'none'; frame-ancestors 'none'")
    return response


def logged_in(page):
    """Open the database as the visitor, or send them to the login page."""
    @wraps(page)
    def wrapper(**arguments):
        with connect_as(request.cookies.get(COOKIE, "")) as connection:
            role = connection.execute("SELECT accounts.my_role()").fetchone()[0]
            if role is None:
                return redirect(url_for("login"))
            return page(connection, role, **arguments)
    return wrapper


@app.template_filter("language")
def language(text):
    """Tell the browser which language a text is in, so it picks the right font."""
    return "ar" if re.search(r"[\u0600-\u06ff]", text) else "en"


@app.template_filter("direction")
def direction(text):
    """Set by us, because with dir="auto" a browser may leave Arabic on the left of the page."""
    return "rtl" if language(text) == "ar" else "ltr"


@app.template_filter("money")
def money(amount):
    """1234.5 becomes 1,234.500. The amount is an exact decimal, so no fils are lost."""
    return f"{amount:,.3f}"


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")
    try:
        token = sign_in(request.form.get("name", ""), request.form.get("password", ""))
    except LoginFailed as reason:
        return render_template("login.html", error=str(reason)), 401
    response = redirect(url_for("ask"))
    # httponly: page scripts can't read it. Strict: other sites can't make the browser send it.
    # On a real server with HTTPS, add secure=True.
    response.set_cookie(COOKIE, token, max_age=SESSION_LENGTH, httponly=True, samesite="Strict")
    return response


@app.post("/logout")
def logout():
    sign_out(request.cookies.get(COOKIE, ""))
    response = redirect(url_for("login"))
    response.delete_cookie(COOKIE, httponly=True, samesite="Strict")
    return response


def write_answer(connection, question):
    """The written answer, or a message about why there is none. None without an API key."""
    client = make_client()
    if client is None:
        return None
    try:
        return answer(client, connection, question)
    except NoAnswer as reason:
        return {"text": f"No answer shown. {reason}", "sources": []}
    except anthropic.APIError:
        return {"text": "The Claude API could not answer just now.", "sources": []}


@app.route("/", methods=["GET", "POST"])
@logged_in
def ask(connection, role):
    question = request.form.get("question", "").strip()[:MAX_QUESTION]
    if not question:
        return render_template("ask.html", role=role)
    sources = Sources()
    try:
        clauses = search_contracts(connection, sources, question)["clauses"]
        reply = write_answer(connection, question)
    except OllamaError as error:
        return render_template("ask.html", role=role, question=question, error=str(error)), 503
    for clause in clauses:
        clause.update(sources.places[clause["source"]])
    return render_template("ask.html", role=role, question=question, clauses=clauses, reply=reply)


@app.get("/invoices")
@logged_in
def invoices(connection, role):
    show = request.args.get("show", "all")
    if show not in FILTERS:
        abort(404)
    sources = Sources()
    found = find_invoices(connection, sources, None, None, show)
    for invoice in found["invoices"]:
        invoice["file"] = sources.places[invoice["source"]]["file"]
    return render_template("invoices.html", role=role, found=found, show=show, filters=FILTERS,
                           today=TODAY)


@app.get("/documents/<file_name>")
@logged_in
def document(connection, role, file_name):
    # A contract is "not found" for staff, exactly like a file that doesn't exist.
    if not connection.execute("SELECT 1 FROM documents WHERE file_name = %s", [file_name]).fetchone():
        abort(404)
    return send_from_directory(ROOT / "data" / "pdfs", file_name, max_age=0)


@app.get("/fonts/<file_name>")
def font(file_name):
    return send_from_directory(ROOT / "assets" / "fonts", file_name)


@app.errorhandler(psycopg.OperationalError)
def database_down(error):
    return render_template("message.html", title="The database isn't running",
                           text="Open Docker Desktop, run “docker compose up -d --wait”, "
                                "then reload this page."), 503


@app.errorhandler(403)
def forged(error):
    return render_template("message.html", title="This form was refused",
                           text="It didn't come from this app. Go back and send it again from here."), 403


@app.errorhandler(404)
def not_found(error):
    return render_template("message.html", title="Not found",
                           text="This page doesn't exist, or your role can't see it."), 404
