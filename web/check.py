"""Test the web pages, mostly by trying to get around them.

Flask's test client plays the browser. Needs the database and Ollama running.
"""

import sys
from urllib.parse import quote

from accounts.testing import temporary_user

from .app import COOKIE, app

HOME = "http://localhost"
SCRIPT = "<script>alert(1)</script>"


def browser(name=None, password=None):
    """A new browser, logged in if a name is given."""
    client = app.test_client()
    if name:
        assert post(client, "/login", name=name, password=password).status_code == 302
    return client


def post(client, path, origin=HOME, **form):
    return client.post(path, data=form, headers={"Origin": origin} if origin else {})


def check_login():
    """Login works, the cookie is protected, and logging out ends it for good."""
    with temporary_user("staff") as (name, password):
        client = app.test_client()
        wrong = post(client, "/login", name=name, password="wrong")
        assert wrong.status_code == 401 and "Set-Cookie" not in wrong.headers
        cookie = post(client, "/login", name=name, password=password).headers["Set-Cookie"]
        assert "HttpOnly" in cookie and "SameSite=Strict" in cookie
        token = client.get_cookie(COOKIE).value
        assert client.get("/invoices").status_code == 200
        post(client, "/logout")
        thief = app.test_client()  # someone who copied the cookie before the logout
        thief.set_cookie(COOKIE, token)
        assert thief.get("/invoices").location == "/login"


def check_needs_login():
    """Without a login, every page and every PDF leads to the login page."""
    for path in ("/", "/invoices", "/documents/invoice-01.pdf", "/documents/contract-01.pdf"):
        assert browser().get(path).location == "/login", path
    assert post(browser(), "/", question="rent").location == "/login"


def check_forged_forms():
    """Forms sent from another website, or under another host name, are refused."""
    with temporary_user("owner") as (name, password):
        client = browser(name, password)
        for origin in ("https://evil.example", "null", None):
            for path in ("/", "/login", "/logout"):
                assert post(client, path, origin, question="rent").status_code == 403, (origin, path)
        assert client.get("/invoices").status_code == 200  # the forged logout did nothing
        assert client.get("/invoices", base_url="http://evil.example").status_code == 400


def check_text_stays_text():
    """Code inside a question or a document is shown as text and can't run."""
    with temporary_user("owner") as (name, password):
        page = post(browser(name, password), "/", question=SCRIPT)
        assert "&lt;script&gt;" in page.text and "<script" not in page.text
        assert "default-src 'none'" in page.headers["Content-Security-Policy"]
    clause = {"file": SCRIPT, "page": 1, "clause": 1, "heading": SCRIPT, "text_from_document": SCRIPT}
    with app.test_request_context():
        page = app.jinja_env.get_template("ask.html").render(
            role="owner", question="x", clauses=[clause], reply={"text": SCRIPT, "sources": [clause]})
    assert page.count("&lt;script&gt;") >= 5 and "<script" not in page


def check_pdfs():
    """Staff can open invoices, but a contract looks exactly like a missing file."""
    with temporary_user("owner") as owner, temporary_user("staff") as staff:
        owner, staff = browser(*owner), browser(*staff)
        assert owner.get("/documents/contract-03.pdf").data.startswith(b"%PDF")
        assert staff.get("/documents/invoice-05.pdf").data.startswith(b"%PDF")
        contract, missing = staff.get("/documents/contract-03.pdf"), staff.get("/documents/nothing.pdf")
        assert contract.status_code == missing.status_code == 404 and contract.data == missing.data
        for path in ("../facts.json", "../../.env", "..\\..\\.env"):  # climbing out of the folder
            assert owner.get("/documents/" + quote(path, safe="")).status_code == 404, path


def check_pages():
    """The owner gets clauses in both languages, staff get invoices only, and the sums are right."""
    with temporary_user("owner") as owner, temporary_user("staff") as staff:
        owner, staff = browser(*owner), browser(*staff)
        page = post(owner, "/", question="Can the glass supplier raise its prices?").text
        assert "/documents/contract-03.pdf#page=1" in page and "45 days" in page
        page = post(owner, "/", question="هل اتفاقية أودويسل حصرية؟").text
        assert "/documents/contract-02.pdf#page=2" in page and "changed by contract-05.pdf" in page
        assert 'class="text" lang="ar" dir="rtl"' in page
        page = post(staff, "/", question="Can the glass supplier raise its prices?").text
        assert "contract-" not in page and "45 days" not in page
        assert "503.833" in staff.get("/invoices?show=overdue").text
        assert "Paper says 180.583" in staff.get("/invoices?show=wrong_total").text
        assert staff.get("/invoices?show=nonsense").status_code == 404


if __name__ == "__main__":
    failed = 0
    for check in (check_login, check_needs_login, check_forged_forms, check_text_stays_text,
                  check_pdfs, check_pages):
        try:
            check()
            print("PASS ", check.__doc__)
        except AssertionError as error:
            failed += 1
            print("FAIL ", check.__doc__, repr(error))
    sys.exit(1 if failed else 0)
