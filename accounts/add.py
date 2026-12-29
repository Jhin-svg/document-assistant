"""Add a user: python -m accounts.add NAME owner|staff

For a name that exists, this sets a new password and role and ends its logins.
"""

import getpass
import re
import sys

from database.connect import connect

from .sessions import HASHER

MIN_LENGTH = 12


def save_user(db, username, role, password):
    db.execute(
        """INSERT INTO accounts.users (username, role, password_hash) VALUES (%s, %s, %s)
           ON CONFLICT (username) DO UPDATE SET role = excluded.role,
                                                password_hash = excluded.password_hash""",
        [username, role, HASHER.hash(password)])
    db.execute("DELETE FROM accounts.sessions WHERE user_id = "
               "(SELECT id FROM accounts.users WHERE username = %s)", [username])
    db.execute("DELETE FROM accounts.login_attempts WHERE username = %s", [username])


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[2] not in ("owner", "staff"):
        raise SystemExit("Usage: python -m accounts.add NAME owner|staff")
    name, role = sys.argv[1].lower(), sys.argv[2]
    if not re.fullmatch(r"[a-z0-9_.-]{1,50}", name):
        raise SystemExit("Use only English letters, digits, dots, dashes and underscores in the name.")
    # getpass doesn't show the password, and it never lands in the shell history.
    password = getpass.getpass(f"New password for {name} (at least {MIN_LENGTH} characters): ")
    if len(password) < MIN_LENGTH:
        raise SystemExit("Too short. Four random words work well.")
    if getpass.getpass("Again: ") != password:
        raise SystemExit("The two passwords are different. Nothing was saved.")
    with connect("docs_owner") as db:
        save_user(db, name, role, password)
    print(f"Saved {name} as {role}")
