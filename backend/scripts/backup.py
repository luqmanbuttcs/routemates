"""Save every table to one file, or bring it back.

.venv\\Scripts\\python -m backend.scripts.backup                    saves backups/routemates-<time>.json
.venv\\Scripts\\python -m backend.scripts.backup --restore <file>   fills an EMPTY database from the file

It works with whichever database the environment variables name. The file holds personal data and
password hashes, so keep it private. The folder backups/ is not in Git. Sessions are not saved.
"""
import argparse
import json
from datetime import datetime
from pathlib import Path

from backend.clock import now
from backend.config import PROJECT_FOLDER
from backend.storage import database

TABLES = ["accounts", "vehicles", "ride_offers", "ride_requests", "bookings", "notifications", "audit_logs"]


def save(folder=PROJECT_FOLDER / "backups"):
    """Read all tables in one transaction, so that they fit together. Returns the path of the file."""
    folder.mkdir(exist_ok=True)
    content = {}
    with database.transaction("REPEATABLE READ") as db:
        content["migrations"] = [row["name"] for row in db.all("SELECT name FROM schema_migrations ORDER BY name")]
        for table in TABLES:
            generated = [row["Field"] for row in db.all(f"SHOW COLUMNS FROM {table}") if "GENERATED" in row["Extra"]]
            content[table] = [{name: value for name, value in row.items() if name not in generated}
                              for row in db.all(f"SELECT * FROM {table} ORDER BY id")]
    path = folder / f"routemates-{now():%Y%m%d-%H%M%S}.json"
    path.write_text(json.dumps(content, default=datetime.isoformat, ensure_ascii=False, indent=1), encoding="utf-8")
    return path


def restore(path):
    """Fill an empty database. Nothing is saved when any row is refused. Returns the number of rows."""
    try:
        content = json.loads(Path(path).read_text(encoding="utf-8"))
        if not all(isinstance(content[name], list) for name in ["migrations", *TABLES]):
            raise ValueError("a table is not a list")
    except (OSError, ValueError, TypeError, KeyError) as error:
        raise database.StorageError("This file cannot be read, or it is not a complete RouteMates backup.") from error
    database.migrate()
    with database.transaction() as db:
        if [row["name"] for row in db.all("SELECT name FROM schema_migrations ORDER BY name")] != content["migrations"]:
            raise database.StorageError("The file comes from another version of the tables.")
        if any(db.value(f"SELECT COUNT(*) AS n FROM {table}") for table in TABLES):
            raise database.StorageError("This database is not empty. Restore into a new, empty database.")
        count = 0
        for table in TABLES:
            for row in content[table]:
                columns = ", ".join(row)
                db.run(f"INSERT INTO {table} ({columns}) VALUES ({', '.join(['%s'] * len(row))})", tuple(row.values()))
                count += 1
    return count


def main():
    parser = argparse.ArgumentParser(description="Back up or restore the database.")
    parser.add_argument("--restore", metavar="FILE")
    options = parser.parse_args()
    try:
        if options.restore:
            print(f"Restored {restore(options.restore)} rows.")
        else:
            print(f"Saved {save()}")
    except database.StorageError as error:
        raise SystemExit(str(error))


if __name__ == "__main__":
    main()
