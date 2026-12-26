"""Create the only Admin: .venv\\Scripts\\python -m backend.scripts.create_admin

It asks for the email, the name and the password. Nothing is shown or saved in a file, and MySQL gets
only the Argon2id hash. There can be one Admin. If the password is lost, run it with --reset-password
on the computer that has access to the database.
"""
import argparse
import getpass
import re

from backend import config
from backend.clock import now
from backend.services import accounts, checks
from backend.services.errors import UserError
from backend.storage import database


def ask_password(email):
    print("The password does not appear while you type.")
    return checks.password(getpass.getpass("Password: "), getpass.getpass("Repeat the password: "), email)


def create():
    with database.transaction() as db:
        if db.one("SELECT id FROM accounts WHERE role = 'ADMIN'"):
            raise UserError("There is already an Admin account. Nothing was changed.")
    email = input("Admin email: ").strip().lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) or len(email) > 190:
        raise UserError("This is not a complete email address.")
    if re.fullmatch(config.STUDENT_EMAIL_PATTERN, email):
        raise UserError("Use an address that no Student or Driver account needs.")
    full_name = checks.text(input("Admin name: "), "the name", 100)
    password = ask_password(email)
    with database.transaction() as db:
        accounts.insert_account(db, email, password, full_name, "ADMIN", "ACTIVE")
    print("The Admin account is ready. Log in at /admin/login.")


def reset_password():
    with database.transaction() as db:
        account = db.one("SELECT id, email FROM accounts WHERE role = 'ADMIN'")
    if account is None:
        raise UserError("There is no Admin account yet. Run this script without --reset-password.")
    print(f"New password for {account['email']}.")
    password = ask_password(account["email"])
    with database.transaction() as db:
        db.run("UPDATE accounts SET password_hash = %s, updated_at = %s WHERE id = %s",
               (accounts.hash_password(password), now(), account["id"]))
        accounts.end_sessions(db, account["id"])
        db.run("DELETE FROM login_failures WHERE email = %s", (account["email"],))
    print("The password was changed, and every Admin session has ended.")


def main():
    parser = argparse.ArgumentParser(description="Create the only Admin account.")
    parser.add_argument("--reset-password", action="store_true")
    options = parser.parse_args()
    try:
        database.migrate()
        reset_password() if options.reset_password else create()
    except (UserError, database.StorageError) as error:
        raise SystemExit(str(error))


if __name__ == "__main__":
    main()
