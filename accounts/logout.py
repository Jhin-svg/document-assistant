"""Log out on this computer: python -m accounts.logout"""

from .sessions import TOKEN_FILE, sign_out

if __name__ == "__main__":
    if TOKEN_FILE.exists():
        sign_out(TOKEN_FILE.read_text())
        TOKEN_FILE.unlink()
    print("Logged out")
