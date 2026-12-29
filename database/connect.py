"""Open a connection as one of the three database users.

docs_owner   creates the tables and loads the data. Only setup scripts use it.
docs_reader  can only read, and sees nothing until someone logs in. The assistant uses it.
docs_login   checks passwords and starts logins. It can't read any document.
"""

from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = ROOT / ".env"


def read_env():
    """Read the NAME=value lines in .env."""
    if not ENV_FILE.exists():
        raise SystemExit('No .env file. Run "python -m database.make_env" first.')
    lines = ENV_FILE.read_text().splitlines()
    return dict(line.split("=", 1) for line in lines if "=" in line)


def connect(user):
    env = read_env()
    password = {"docs_owner": "OWNER_PASSWORD", "docs_reader": "READER_PASSWORD",
                "docs_login": "LOGIN_PASSWORD"}[user]
    if password not in env:
        raise SystemExit(f'.env has no {password}. Run "python -m database.make_env" to add it.')
    return psycopg.connect(
        host="127.0.0.1", port=env["DB_PORT"], dbname="document_assistant",
        user=user, password=env[password],
        options="-c search_path=shop,public",  # our tables, then pgvector's type
    )
