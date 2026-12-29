"""Log in, log out, and open the database as the person who is logged in.

A login gives a random token that works for 8 hours. The database finds the role
from the token, so our Python code never decides who may see what.
"""

import hashlib
import secrets
from datetime import timedelta

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from database.connect import ROOT, connect

HASHER = PasswordHasher()  # Argon2id. The defaults are stronger than OWASP's minimum.
NOBODY = HASHER.hash(secrets.token_urlsafe())  # compared when the name doesn't exist
SESSION_LENGTH = timedelta(hours=8)
FREE_GUESSES = 5
TOKEN_FILE = ROOT / ".session"  # Git ignores it


class LoginFailed(Exception):
    pass


def hash_token(token):
    """A fast hash is fine here: a random token can't be guessed, unlike a password."""
    return hashlib.sha256(token.encode()).digest()


def sign_in(username, password):
    """Return a new token, or raise LoginFailed."""
    username = username.strip().lower()[:50]
    with connect("docs_login") as db:
        db.execute("INSERT INTO accounts.login_attempts (username) VALUES (%s) ON CONFLICT DO NOTHING",
                   [username])
        # FOR UPDATE makes guesses for one name wait in line, so many at once can't beat the count.
        failures, locked = db.execute(
            """SELECT failures, locked_until > clock_timestamp() FROM accounts.login_attempts
               WHERE username = %s FOR UPDATE""", [username]).fetchone()
        if locked:
            raise LoginFailed("Too many wrong guesses. Wait a few minutes and try again.")

        user = db.execute("SELECT id, password_hash FROM accounts.users WHERE username = %s",
                          [username]).fetchone()
        user_id, password_hash = user or (None, NOBODY)
        try:
            # An unknown name takes as long as a real one, so the time gives nothing away.
            HASHER.verify(password_hash, password)
            right = user_id is not None
        except VerifyMismatchError:
            right = False

        if not right:
            failures += 1
            # 1 minute after the 5th wrong guess, then 2, 4, 8 and at most 15.
            minutes = 0 if failures < FREE_GUESSES else min(2 ** min(failures - FREE_GUESSES, 4), 15)
            db.execute("""UPDATE accounts.login_attempts SET failures = %s,
                          locked_until = clock_timestamp() + %s WHERE username = %s""",
                       [failures, timedelta(minutes=minutes), username])
            db.commit()  # keep the count, even though we raise an error next
            raise LoginFailed("Wrong name or password.")

        token = secrets.token_urlsafe(32)
        db.execute("DELETE FROM accounts.login_attempts WHERE username = %s", [username])
        db.execute("DELETE FROM accounts.sessions WHERE expires_at <= now()")
        db.execute("INSERT INTO accounts.sessions VALUES (%s, %s, now() + %s)",
                   [hash_token(token), user_id, SESSION_LENGTH])
    return token


def sign_out(token):
    with connect("docs_login") as db:
        db.execute("DELETE FROM accounts.sessions WHERE token_hash = %s", [hash_token(token)])


def connect_as(token):
    """Open the read-only connection, carrying the token of the person logged in."""
    connection = connect("docs_reader")
    connection.execute("SELECT set_config('app.session', %s, false)", [token])
    connection.commit()
    return connection


def connect_logged_in():
    """The same, for the person who logged in on this computer."""
    token = TOKEN_FILE.read_text() if TOKEN_FILE.exists() else ""
    connection = connect_as(token)
    if connection.execute("SELECT accounts.my_role()").fetchone()[0] is None:
        connection.close()
        raise SystemExit('You are not logged in. Run "python -m accounts.login" first.')
    return connection
