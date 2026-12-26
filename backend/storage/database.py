"""The only file that opens a MySQL connection.

Every transaction opens a connection, does one job and closes it again. Short connections keep the code
simple, and they let the free Railway database go to sleep when nobody uses the website. Values are
always sent as %s parameters, never joined into the SQL text.
"""
import logging
import time
from contextlib import contextmanager
from functools import wraps
from pathlib import Path

import mysql.connector
from mysql.connector import errorcode

from backend import config
from backend.clock import now

MIGRATIONS = Path(__file__).resolve().parent / "migrations"
RETRIES = 4
log = logging.getLogger("routemates")


NO_FREE_CONNECTION = (errorcode.ER_CON_COUNT_ERROR, errorcode.ER_TOO_MANY_USER_CONNECTIONS)


class StorageError(Exception):
    """The database could not do the job. The message is safe to show to a visitor."""


class DuplicateError(StorageError):
    """A UNIQUE rule refused the change. rule is the name of the rule in the migration."""

    def __init__(self, rule):
        super().__init__("This value is already in use.")
        self.rule = rule


class BusyError(StorageError):
    """Two transactions waited for each other. MySQL undid this one completely, so it can run again."""


class Database:
    """A few short helpers around one open transaction."""

    def __init__(self, cursor):
        self.cursor = cursor
        self.events = []        # for the log of the server, written only when the transaction was saved

    def event(self, text):
        """Remember what happened. Use ids only: no names, emails, passwords or tokens."""
        self.events.append(text)

    def execute(self, sql, values):
        """Send one statement. An error becomes one of our own, so services can answer it at once."""
        try:
            self.cursor.execute(sql, values)
        except mysql.connector.Error as error:
            raise friendly_error(error) from error

    def all(self, sql, values=()):
        """Return every row as a dict of column name -> value."""
        self.execute(sql, values)
        return self.cursor.fetchall()

    def one(self, sql, values=()):
        """Return the first row, or None."""
        rows = self.all(sql, values)
        return rows[0] if rows else None

    def value(self, sql, values=()):
        """Return the first column of the first row."""
        return next(iter(self.one(sql, values).values()))

    def run(self, sql, values=()):
        """Change data. Returns the new id for an INSERT, and the number of changed rows otherwise."""
        self.execute(sql, values)
        return self.cursor.lastrowid or self.cursor.rowcount


def connect():
    """Open a connection. When MySQL has no free one, wait a moment: nothing has happened yet, so this is safe."""
    for attempt in range(RETRIES):
        try:
            return mysql.connector.connect(
                host=config.MYSQL_HOST, port=config.MYSQL_PORT, user=config.MYSQL_USER, password=config.MYSQL_PASSWORD,
                database=config.MYSQL_DATABASE, charset="utf8mb4", connection_timeout=10)
        except mysql.connector.Error as error:
            # 10048: Windows has no free local port for a moment, because very many connections were just closed.
            wait_helps = error.errno in NO_FREE_CONNECTION or "(10048)" in str(error.msg)
            if not wait_helps or attempt == RETRIES - 1:
                raise
            time.sleep(0.1 * (attempt + 1))


@contextmanager
def transaction(isolation_level="READ COMMITTED"):
    """Give a Database: saved if all goes well, undone completely if anything fails.

    READ COMMITTED lets every SELECT see what other transactions have saved, so that a check after
    waiting for a lock never uses old values. The backup asks for REPEATABLE READ: one fixed picture.
    """
    connection = None
    try:
        connection = connect()
        connection.start_transaction(isolation_level=isolation_level)
        db = Database(connection.cursor(dictionary=True, buffered=True))
        yield db
        connection.commit()
        for text in db.events:
            log.info(text)
    except mysql.connector.Error as error:
        undo(connection)
        raise friendly_error(error) from error
    except BaseException:
        undo(connection)
        raise
    finally:
        if connection is not None:
            connection.close()


def undo(connection):
    """Roll back. If the connection itself is broken, MySQL has already done that.

    Every error is ignored here, because the first error is the one to report. A lost connection gives an
    error of the C library that is not a mysql.connector.Error.
    """
    try:
        if connection is not None:
            connection.rollback()
    except Exception as error:
        log.warning("The rollback was not possible (%s). MySQL does it by itself.", type(error).__name__)


def retry_when_busy(action):
    """Run a whole action again after a deadlock. MySQL undid it, so nothing happens twice."""
    @wraps(action)
    def run(*values, **named):
        for attempt in range(RETRIES):
            try:
                return action(*values, **named)
            except BusyError:
                if attempt == RETRIES - 1:
                    raise
                time.sleep(0.05 * (attempt + 1))
    return run


def friendly_error(error):
    """Turn a MySQL error into a short message without passwords or SQL."""
    if error.errno == errorcode.ER_DUP_ENTRY:
        return DuplicateError(str(error.msg).rsplit(".", 1)[-1].rstrip("'"))
    log.warning("MySQL error %s", error.errno)
    if error.errno in (errorcode.ER_LOCK_DEADLOCK, errorcode.ER_LOCK_WAIT_TIMEOUT, *NO_FREE_CONNECTION):
        return BusyError("Many people are booking at this moment. Try again.")
    if error.errno == errorcode.ER_ACCESS_DENIED_ERROR:
        return StorageError("MySQL refused the user name or password. Check the .env file.")
    if error.errno in (errorcode.ER_BAD_DB_ERROR, errorcode.ER_DBACCESS_DENIED_ERROR):
        return StorageError("The MySQL database does not exist yet, or this user may not open it.")
    if error.errno in (errorcode.CR_CONN_HOST_ERROR, errorcode.CR_CONNECTION_ERROR,
                       errorcode.CR_UNKNOWN_HOST, errorcode.CR_SERVER_LOST):
        return StorageError("Could not reach the MySQL server. Check that it is running.")
    return StorageError("The database could not complete this change.")


# ---- migrations ----

def split_statements(text):
    """The statements of one migration file. Comment lines are dropped first."""
    lines = [line for line in text.splitlines() if not line.strip().startswith("--")]
    return [part.strip() for part in "\n".join(lines).split(";") if part.strip()]


def migrate():
    """Run every migration file that has not run in this database yet, in order. Returns their names.

    A lock in MySQL stops two starting applications from doing this at the same time. MySQL saves each
    CREATE TABLE at once, so the files say IF NOT EXISTS and can safely run again after a failure.
    """
    with transaction() as db:
        if db.value("SELECT GET_LOCK('routemates_migrations', 30) AS got") != 1:
            raise BusyError("Another copy of RouteMates is preparing the database. Try again.")
        try:
            db.run("CREATE TABLE IF NOT EXISTS schema_migrations ("
                   "name VARCHAR(100) NOT NULL PRIMARY KEY, applied_at DATETIME NOT NULL)")
            done = [row["name"] for row in db.all("SELECT name FROM schema_migrations")]
            added = []
            for path in sorted(MIGRATIONS.glob("*.sql")):
                if path.name in done:
                    continue
                for statement in split_statements(path.read_text(encoding="utf-8")):
                    db.run(statement)
                db.run("INSERT INTO schema_migrations (name, applied_at) VALUES (%s, %s)", (path.name, now()))
                added.append(path.name)
            return added
        finally:
            db.value("SELECT RELEASE_LOCK('routemates_migrations') AS released")
