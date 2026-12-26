"""Run once on the laptop: .venv\\Scripts\\python -m backend.scripts.create_local_database

It asks for your MySQL root password, creates the databases and a separate MySQL user for RouteMates,
and writes the new user's password into .env. Your root password is used once and never saved.
"""
import getpass
import secrets

import mysql.connector

from backend.config import PROJECT_FOLDER

HOST = "localhost"
PORT = 3306
USER = "routemates"
DATABASES = ["routemates", "routemates_test"]   # the second one is only for the automatic tests

ENV_TEXT = """APP_HOST=127.0.0.1
PORT=8080
STORAGE_SECRET={secret}

MYSQLHOST={host}
MYSQLPORT={port}
MYSQLUSER={user}
MYSQLPASSWORD={password}
MYSQLDATABASE=routemates
"""


def main():
    env_file = PROJECT_FOLDER / ".env"
    if env_file.exists():
        raise SystemExit(".env already exists, so nothing was changed. Rename it first to start again.")
    root_password = getpass.getpass("MySQL root password (nothing appears while you type): ")
    try:
        connection = mysql.connector.connect(host=HOST, port=PORT, user="root", password=root_password)
    except mysql.connector.Error as error:
        raise SystemExit(f"Could not sign in to MySQL as root. ({error.msg})")
    password = secrets.token_urlsafe(18)
    cursor = connection.cursor()
    try:
        cursor.execute(f"CREATE USER IF NOT EXISTS '{USER}'@'localhost'")
        cursor.execute(f"ALTER USER '{USER}'@'localhost' IDENTIFIED BY %s", (password,))
        for database in DATABASES:
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {database} CHARACTER SET utf8mb4")
            cursor.execute(f"GRANT ALL PRIVILEGES ON {database}.* TO '{USER}'@'localhost'")
        env_file.write_text(ENV_TEXT.format(host=HOST, port=PORT, user=USER, password=password,
                                             secret=secrets.token_urlsafe(48)), encoding="utf-8")
    except mysql.connector.Error as error:
        raise SystemExit(f"MySQL refused a step. ({error.msg})")
    finally:
        cursor.close()
        connection.close()
    print("Done. The databases are ready and .env was written. Next: python -m backend.scripts.create_admin")


if __name__ == "__main__":
    main()
