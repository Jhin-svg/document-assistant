"""Test the login, and that staff can't reach a contract by any route.

Needs Ollama running, because it also asks the search. The users it makes are deleted.
"""

import json
import sys

import psycopg

from assistant.answer import answer
from assistant.check import StandIn, call, final
from assistant.tools import Sources, run_tool
from database.connect import ROOT, connect
from search.embed import embed
from search.find import rank

from .sessions import FREE_GUESSES, LoginFailed, connect_as, hash_token, sign_in, sign_out
from .testing import logged_in_as, temporary_user

TABLES = ("suppliers", "documents", "invoices", "invoice_lines", "payments", "contracts", "passages")


def count(connection, table, where="true"):
    return connection.execute(f"SELECT count(*) FROM {table} WHERE {where}").fetchone()[0]


def login_error(name, password):
    """The message a login fails with, or None if it works."""
    try:
        sign_in(name, password)
    except LoginFailed as reason:
        return str(reason)


def denied(connection, statement):
    try:
        with connection.transaction(force_rollback=True):
            connection.execute(statement)
    except psycopg.errors.InsufficientPrivilege:
        return True
    return False


def check_tables():
    """Staff see the 15 invoices and no contract, clause, contract file or landlord."""
    with logged_in_as("owner") as owner, logged_in_as("staff") as staff:
        assert [count(owner, t) for t in TABLES] == [8, 20, 15, count(owner, "invoice_lines"), 10, 5, 78]
        assert [count(staff, t) for t in TABLES] == [7, 15, 15, count(owner, "invoice_lines"), 10, 0, 0]
        assert count(staff, "documents", "kind = 'contract'") == 0


def check_search():
    """Search gives staff no clause for any test question, in English or Arabic."""
    questions = json.loads((ROOT / "data" / "search_questions.json").read_text(encoding="utf-8"))
    texts = [q[language] for q in questions for language in ("en", "ar")]
    with logged_in_as("owner") as owner, logged_in_as("staff") as staff:
        for text, vector in zip(texts, embed(texts)):
            assert len(rank(owner, text, vector)) == 3 and rank(staff, text, vector) == [], text


def check_assistant():
    """For staff, the assistant sends Claude invoices but no contract text."""
    question = "Can Glimmerquill Glass raise its prices?"
    with logged_in_as("owner") as owner, logged_in_as("staff") as staff:
        assert "Prices are stated" in run_tool(owner, Sources(), "search_contracts", {"question": question})
        claude = StandIn(call("search_contracts", question=question),
                         call("find_invoices", invoice_number=None, supplier_id=None, show="all"),
                         call("list_suppliers"), final("I can't see that.", found=False))
        answer(claude.client, staff, question)
        results = [m["content"][0]["content"] for m in claude.requests[-1]["messages"][1:]
                   if m["role"] == "user"]
        assert json.loads(results[0])["clauses"] == [] and json.loads(results[1])["count"] == 15
        assert not any("contract-" in text or "Prices are stated" in text for text in results)


def check_not_logged_in():
    """With no login, or a made-up, ended or expired one, nothing comes back."""
    with temporary_user("owner") as (name, password), connect("docs_owner") as admin:
        ended, expired = sign_in(name, password), sign_in(name, password)
        sign_out(ended)
        admin.execute("UPDATE accounts.sessions SET expires_at = now() - interval '1 second' "
                      "WHERE token_hash = %s", [hash_token(expired)])
        admin.commit()
        for token in ("", "owner", ended, expired):
            with connect_as(token) as connection:
                assert [count(connection, t) for t in TABLES] == [0] * len(TABLES), token
        with connect("docs_reader") as connection:  # never even sent a token
            assert [count(connection, t) for t in TABLES] == [0] * len(TABLES)


def check_wrong_password():
    """A wrong password fails with the same message as a name that doesn't exist."""
    with temporary_user("staff") as (name, password), temporary_user("staff") as (missing, _):
        with connect("docs_owner") as admin:
            admin.execute("DELETE FROM accounts.users WHERE username = %s", [missing])
        assert login_error(name, password) is None
        assert login_error(name, password + "x") == login_error(missing, password) != None


def check_slow_down():
    """After 5 wrong guesses even the right password has to wait."""
    with temporary_user("staff") as (name, password):
        for _ in range(FREE_GUESSES):
            assert "Wrong" in login_error(name, "wrong password")
        assert "Too many" in login_error(name, password)
        with connect("docs_owner") as admin:  # pretend the wait is over
            admin.execute("UPDATE accounts.login_attempts SET locked_until = now() WHERE username = %s",
                          [name])
        assert login_error(name, password) is None


def check_secrets():
    """Passwords and tokens are stored only as hashes, and the assistant can't read even those."""
    with temporary_user("staff") as (name, password), connect("docs_owner") as admin:
        token = sign_in(name, password)
        stored = str(admin.execute("SELECT u, s FROM accounts.users u JOIN accounts.sessions s "
                                   "ON s.user_id = u.id WHERE username = %s", [name]).fetchall())
        assert "$argon2id$" in stored and password not in stored and token not in stored
        with connect_as(token) as reader, connect("docs_login") as login:
            for table in ("users", "sessions", "login_attempts"):
                assert denied(reader, f"SELECT * FROM accounts.{table}"), table
            assert denied(reader, "UPDATE accounts.users SET role = 'owner'")
            assert denied(login, "UPDATE accounts.users SET role = 'owner'")
            assert denied(login, "SELECT * FROM shop.passages")


if __name__ == "__main__":
    failed = 0
    for check in (check_tables, check_search, check_assistant, check_not_logged_in,
                  check_wrong_password, check_slow_down, check_secrets):
        try:
            check()
            print("PASS ", check.__doc__)
        except AssertionError as error:
            failed += 1
            print("FAIL ", check.__doc__, error)
    sys.exit(1 if failed else 0)
