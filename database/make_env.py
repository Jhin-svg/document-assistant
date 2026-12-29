"""Create .env with random passwords. Git ignores that file, so they stay private.

Run it again after an update: it adds what is missing and never changes a line, because
the database keeps the passwords it was created with.
"""

import secrets

from .connect import ENV_FILE, read_env

if __name__ == "__main__":
    ENV_FILE.touch(mode=0o600)  # readable by you only
    env = read_env()
    values = {"OWNER_PASSWORD": secrets.token_urlsafe(24), "READER_PASSWORD": secrets.token_urlsafe(24),
              "LOGIN_PASSWORD": secrets.token_urlsafe(24), "DB_PORT": "5433"}
    missing = [name for name in values if name not in env]
    text = ENV_FILE.read_text()
    if text and not text.endswith("\n"):
        text += "\n"
    ENV_FILE.write_text(text + "".join(f"{name}={values[name]}\n" for name in missing))
    print("Added to .env:", ", ".join(missing) or "nothing, it was complete")
