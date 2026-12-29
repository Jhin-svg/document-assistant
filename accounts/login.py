"""Log in on this computer: python -m accounts.login"""

import getpass

from .sessions import TOKEN_FILE, LoginFailed, sign_in

if __name__ == "__main__":
    try:
        token = sign_in(input("Name: "), getpass.getpass("Password: "))
    except LoginFailed as reason:
        raise SystemExit(str(reason))
    TOKEN_FILE.unlink(missing_ok=True)
    TOKEN_FILE.touch(mode=0o600)  # readable by you only
    TOKEN_FILE.write_text(token)
    print("Logged in for 8 hours")
