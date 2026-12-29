"""A throwaway user for the checks, deleted again afterwards."""

import secrets
from contextlib import contextmanager

from database.connect import connect

from .add import save_user
from .sessions import connect_as, sign_in


@contextmanager
def temporary_user(role):
    """Give a name and password that work until the block ends."""
    name, password = f"test-{secrets.token_hex(6)}", secrets.token_urlsafe(16)
    with connect("docs_owner") as db:
        save_user(db, name, role, password)
    try:
        yield name, password
    finally:
        with connect("docs_owner") as db:
            db.execute("DELETE FROM accounts.users WHERE username = %s", [name])
            db.execute("DELETE FROM accounts.login_attempts WHERE username = %s", [name])


@contextmanager
def logged_in_as(role):
    """Give a connection logged in as a throwaway owner or staff member."""
    with temporary_user(role) as (name, password), connect_as(sign_in(name, password)) as connection:
        yield connection
