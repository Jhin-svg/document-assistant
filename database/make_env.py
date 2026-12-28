"""Create .env with random passwords. Git ignores that file, so they stay private."""

import secrets

from .connect import ENV_FILE

if __name__ == "__main__":
    if ENV_FILE.exists():
        # The database keeps the passwords it was created with, so never replace them.
        print(".env already exists, nothing changed")
    else:
        ENV_FILE.touch(mode=0o600)  # readable by you only
        ENV_FILE.write_text(
            f"OWNER_PASSWORD={secrets.token_urlsafe(24)}\n"
            f"READER_PASSWORD={secrets.token_urlsafe(24)}\n"
            "DB_PORT=5433\n"
        )
        print("Created .env")
