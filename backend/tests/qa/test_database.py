"""Section R: the rules inside MySQL, migrations, lost connections and backups. Real MySQL, no replacement."""
import json
import threading
import time
from datetime import datetime

import mysql.connector
import pytest

from backend import config
from backend.clock import now
from backend.scripts import backup
from backend.services import accounts, admin, rides
from backend.services.app_state import AppState
from backend.services.errors import UserError
from backend.storage import database
from backend.storage.database import BusyError, DuplicateError, StorageError, transaction
from backend.tests.app.conftest import PASSWORD, SARA, TABLES
from backend.tests.qa.reconcile import assert_consistent


def query(sql, values=()):
    with transaction() as db:
        return db.all(sql, values)


def snapshot():
    return {table: query(f"SELECT * FROM {table} ORDER BY 1") for table in TABLES}


@pytest.fixture
def full(world):
    """At least one row in every table."""
    driver = world.driver()
    offer = world.offer(driver)
    student, request, booking = world.booking(driver, offer)
    accounts.login("STUDENT", world.row("accounts", student)["email"], PASSWORD)
    with pytest.raises(UserError):
        accounts.login("STUDENT", "2000cs000@student.uet.edu.pk", PASSWORD)
    world.ids = {"accounts": student, "vehicles": world.row("ride_offers", offer)["vehicle_id"], "ride_offers": offer,
                 "ride_requests": request, "bookings": booking}
    return world


# ---- the rules of the tables. The lists come from MySQL itself, so a new column or rule is tested too. ----

def test_r001_r002_a_new_database_and_a_second_start(empty_database):
    with transaction() as db:
        for table in TABLES + ["schema_migrations"]:
            db.run(f"DROP TABLE {table}")
    names = [path.name for path in sorted(database.MIGRATIONS.glob("*.sql"))]
    assert database.migrate() == names
    assert {row["n"] for row in query("SELECT table_name AS n FROM information_schema.tables WHERE table_schema = DATABASE()")} \
        == set(TABLES + ["schema_migrations"])
    before = query("SELECT * FROM schema_migrations")
    assert database.migrate() == [] and query("SELECT * FROM schema_migrations") == before


def test_r014_every_required_column_refuses_null(full):
    columns = query("SELECT table_name AS t, column_name AS c FROM information_schema.columns WHERE table_schema = DATABASE() "
                    "AND is_nullable = 'NO' AND extra NOT LIKE '%%auto_increment%%' AND table_name <> 'schema_migrations'")
    assert len(columns) > 50
    before = snapshot()
    for column in columns:
        assert before[column["t"]], f"{column['t']} is empty, so this test would prove nothing"
        with pytest.raises(StorageError), transaction() as db:
            db.run(f"UPDATE {column['t']} SET {column['c']} = NULL")
            pytest.fail(f"{column['t']}.{column['c']} accepted NULL")
    assert snapshot() == before


def test_r010_r013_every_foreign_key_refuses_a_missing_parent(full):
    keys = query("SELECT table_name AS t, column_name AS c, constraint_name AS k FROM information_schema.key_column_usage "
                 "WHERE table_schema = DATABASE() AND referenced_table_name IS NOT NULL")
    assert {row["k"] for row in keys} == {
        "session_account", "vehicle_driver", "offer_vehicle", "offer_driver", "request_student", "booking_offer",
        "booking_request", "notification_account", "audit_admin"}
    before = snapshot()
    for key in keys:
        with pytest.raises(StorageError), transaction() as db:
            db.run(f"UPDATE {key['t']} SET {key['c']} = 99999999 ORDER BY 1 LIMIT 1")
            pytest.fail(f"{key['k']} accepted a missing parent")
    for table in ("accounts", "vehicles", "ride_offers", "ride_requests"):       # and a parent cannot go away
        with pytest.raises(StorageError), transaction() as db:
            db.run(f"DELETE FROM {table}")
    assert snapshot() == before


CHECKS = {
    "account_role": "UPDATE accounts SET role = 'BOSS' WHERE id = {accounts}",
    "account_status": "UPDATE accounts SET status = 'MAYBE' WHERE id = {accounts}",
    "account_email_lowercase": "UPDATE accounts SET email = 'BIG@x.pk' WHERE id = {accounts}",
    "vehicle_category": "UPDATE vehicles SET category = 'TRUCK' WHERE id = {vehicles}",
    "vehicle_status": "UPDATE vehicles SET status = 'BROKEN' WHERE id = {vehicles}",
    "vehicle_capacity": "UPDATE vehicles SET passenger_capacity = 0 WHERE id = {vehicles}",
    "offer_status": "UPDATE ride_offers SET status = 'OPEN' WHERE id = {ride_offers}",
    "offer_limits": "UPDATE ride_offers SET radius_m = -1 WHERE id = {ride_offers}",
    "offer_seats": "UPDATE ride_offers SET seats_available = seats_offered + 1 WHERE id = {ride_offers}",
    "offer_full_means_no_seats": "UPDATE ride_offers SET status = 'FULL' WHERE id = {ride_offers}",
    "request_status": "UPDATE ride_requests SET status = 'LOST' WHERE id = {ride_requests}",
    "booking_status": "UPDATE bookings SET status = 'LOST' WHERE id = {bookings}",
}


def test_r016_every_check_rule_refuses_a_wrong_value(full):
    rules = query("SELECT constraint_name AS k FROM information_schema.check_constraints WHERE constraint_schema = DATABASE()")
    assert {row["k"] for row in rules} == set(CHECKS)
    for name, sql in CHECKS.items():
        with pytest.raises(StorageError) as error, transaction() as db:
            db.run(sql.format(**full.ids))
        # A TRUCK also breaks the rule for its seats, and MySQL reports only one of the two
        names = [name, "vehicle_capacity"] if name == "vehicle_category" else [name]
        assert any(one in str(error.value.__cause__) for one in names), name
    for capacity, category in [(15, "CAR"), (2, "MOTORCYCLE")]:
        with pytest.raises(StorageError), transaction() as db:
            db.run("UPDATE vehicles SET passenger_capacity = %s, category = %s", (capacity, category))


def copy_row(table, record_id, **changes):
    """Insert the same row once more, with a new id and these changes."""
    row = query(f"SELECT * FROM {table} WHERE id = %s", (record_id,))[0]
    generated = [c["Field"] for c in query(f"SHOW COLUMNS FROM {table}") if "GENERATED" in c["Extra"]]
    row = {name: value for name, value in row.items() if name not in generated and name != "id"} | changes
    with transaction() as db:
        return db.run(f"INSERT INTO {table} ({', '.join(row)}) VALUES ({', '.join(['%s'] * len(row))})", tuple(row.values()))


def test_r011_r012_r015_every_unique_rule(full):
    ids = full.ids
    other_driver = full.driver()
    for rule, table, record_id, changes in [
            ("one_account_per_email", "accounts", ids["accounts"], {}),
            ("only_one_admin", "accounts", full.admin, {"email": "second@example.com"}),
            ("one_current_vehicle_per_driver", "vehicles", ids["vehicles"], {"registration_number": "OTHER-1"}),
            ("one_current_owner_per_plate", "vehicles", ids["vehicles"], {"driver_id": full.student()}),
            ("one_open_booking_per_offer_and_student", "bookings", ids["bookings"], {"status": "PENDING"}),
            ("one_accepted_booking_per_request", "bookings", ids["bookings"],
             {"offer_id": full.offer(other_driver)}),
            ("PRIMARY", "accounts", ids["accounts"], {"email": "third@example.com", "id": ids["accounts"]})]:
        with pytest.raises(DuplicateError) as error:
            copy_row(table, record_id, **changes)
        assert error.value.rule == rule
    copy_row("bookings", ids["bookings"], status="CANCELLED")              # history may repeat
    copy_row("vehicles", ids["vehicles"], status="RETIRED")


def test_r023_the_important_searches_use_an_index(full):
    for sql, table in [
            ("SELECT * FROM accounts WHERE email = 'x'", "accounts"),
            ("SELECT * FROM sessions WHERE token_hash = 'x'", "sessions"),
            ("SELECT * FROM ride_offers WHERE status = 'ACTIVE' AND departure_at BETWEEN '2026-01-01' AND '2026-01-02'", "ride_offers"),
            ("SELECT * FROM ride_requests WHERE status = 'ACTIVE' AND departure_at BETWEEN '2026-01-01' AND '2026-01-02'", "ride_requests"),
            ("SELECT * FROM bookings WHERE offer_id = 1", "bookings"), ("SELECT * FROM bookings WHERE student_id = 1", "bookings"),
            ("SELECT * FROM notifications WHERE account_id = 1 AND read_at IS NULL", "notifications")]:
        plan = query("EXPLAIN " + sql)[0]
        assert plan["possible_keys"] or "no matching row" in str(plan["Extra"]), (table, plan)


# ---- migrations ----

def test_r024_the_table_of_the_first_version_is_left_alone(empty_database):
    """The first version had only a table called students. The new tables have other names and do not touch it."""
    with transaction() as db:
        db.run("CREATE TABLE IF NOT EXISTS students (registration_number VARCHAR(20) NOT NULL PRIMARY KEY, name VARCHAR(100))")
        db.run("REPLACE INTO students VALUES ('2099-CS-001', 'Old Row')")
        db.run("DELETE FROM schema_migrations")
    try:
        assert database.migrate() and query("SELECT name FROM students") == [{"name": "Old Row"}]
    finally:
        with transaction() as db:
            db.run("DROP TABLE students")


def test_r025_a_failed_migration_is_not_marked_as_done_and_can_be_repeated(world, tmp_path, monkeypatch):
    before = snapshot()
    (tmp_path / "001_accounts_vehicles_rides.sql").write_text("SELECT 1", encoding="utf-8")
    second = tmp_path / "002_extra.sql"
    second.write_text("-- a comment; with a semicolon\nCREATE TABLE IF NOT EXISTS qa_extra (id INT);\nCREATE TABLE broken (;",
                      encoding="utf-8")
    monkeypatch.setattr(database, "MIGRATIONS", tmp_path)
    try:
        with pytest.raises(StorageError):
            database.migrate()
        assert "002_extra.sql" not in [row["name"] for row in query("SELECT name FROM schema_migrations")]
        assert snapshot() == before
        second.write_text("CREATE TABLE IF NOT EXISTS qa_extra (id INT);\nALTER TABLE qa_extra ADD note INT;", encoding="utf-8")
        assert database.migrate() == ["002_extra.sql"] and database.migrate() == []
    finally:
        with transaction() as db:
            db.run("DROP TABLE IF EXISTS qa_extra")
            db.run("DELETE FROM schema_migrations WHERE name = '002_extra.sql'")


def test_two_applications_that_start_together(empty_database):
    with transaction() as db:
        for table in TABLES + ["schema_migrations"]:
            db.run(f"DROP TABLE {table}")
    results = []
    threads = [threading.Thread(target=lambda: results.append(database.migrate())) for _ in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sorted(map(len, results)) == [0, 0, 0, 1]


# ---- when something breaks in the middle ----

def test_r017_r018_an_error_after_half_of_an_acceptance_undoes_all(world, monkeypatch):
    driver = world.driver()
    offer = world.offer(driver)
    _, _, booking = world.booking(driver, offer, accepted=False)
    before = snapshot()
    for name in ("change_seats", "set_request_status", "open_bookings"):
        with monkeypatch.context() as patch:
            def fail(*values):
                raise RuntimeError("power cut")
            patch.setattr(rides.lifecycle, name, fail)
            with pytest.raises(RuntimeError):
                rides.accept_booking(driver, booking)
        assert snapshot() == before, name
    rides.accept_booking(driver, booking)
    assert_consistent()


def test_r019_r020_the_connection_dies_during_a_booking(world, monkeypatch):
    """Another connection kills this one after the seat was taken but before anything was saved."""
    driver = world.driver()
    offer = world.offer(driver)
    _, _, booking = world.booking(driver, offer, accepted=False)
    before = snapshot()
    original = rides.lifecycle.change_seats

    def take_the_seat_and_lose_the_connection(db, *values):
        original(db, *values)
        number = db.value("SELECT CONNECTION_ID() AS n")
        killer = database.connect()
        killer.cursor().execute(f"KILL {number}")
        killer.close()
        time.sleep(0.2)
    with monkeypatch.context() as patch:
        patch.setattr(rides.lifecycle, "change_seats", take_the_seat_and_lose_the_connection)
        with pytest.raises(StorageError) as error:
            rides.accept_booking(driver, booking)
    assert "SELECT" not in str(error.value) and "UPDATE" not in str(error.value)
    assert snapshot() == before
    rides.accept_booking(driver, booking)                                  # the next action simply connects again
    assert_consistent()


def test_a_deadlock_is_repeated_and_nothing_happens_twice(world, monkeypatch):
    calls = []

    @database.retry_when_busy
    def action(limit):
        calls.append(1)
        if len(calls) <= limit:
            raise BusyError("busy")
        return "done"
    monkeypatch.setattr(database.time, "sleep", lambda seconds: None)
    assert action(3) == "done" and len(calls) == 4
    calls.clear()
    with pytest.raises(BusyError):
        action(99)
    assert len(calls) == database.RETRIES


def test_a_real_deadlock_becomes_a_busy_error(world):
    """Two transactions lock two rows in opposite order. MySQL ends one, and the other one finishes."""
    first, second = world.student(), world.student()
    barrier = threading.Barrier(2, timeout=10)
    results = []

    def work(one, two):
        try:
            with transaction() as db:
                db.run("UPDATE accounts SET full_name = 'x' WHERE id = %s", (one,))
                barrier.wait()
                db.run("UPDATE accounts SET full_name = 'x' WHERE id = %s", (two,))
            results.append("saved")
        except BusyError:
            results.append("busy")
    threads = [threading.Thread(target=work, args=pair) for pair in ((first, second), (second, first))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sorted(results) == ["busy", "saved"]


def test_r021_connections_are_closed_after_success_and_failure(world):
    def open_connections():
        return query("SELECT COUNT(*) AS n FROM information_schema.processlist WHERE user = %s AND db = %s",
                     (config.MYSQL_USER, config.MYSQL_DATABASE))[0]["n"]
    before = open_connections()
    student = world.student()
    for _ in range(30):
        rides.requests_of(student)
        with pytest.raises(UserError):
            world.request(student, junction=999)
        with pytest.raises(StorageError), transaction() as db:
            db.run("SELECT * FROM no_such_table")
    time.sleep(0.3)
    assert open_connections() <= before


def test_messages_never_show_sql_or_passwords(world, monkeypatch):
    with pytest.raises(StorageError) as error, transaction() as db:
        db.run("SELECT secret_column FROM accounts")
    assert "secret_column" not in str(error.value)
    for name, value, text in [("MYSQL_PASSWORD", "wrong-secret", "refused"), ("MYSQL_DATABASE", "not_there", "does not exist"),
                              ("MYSQL_HOST", "no-such-host.invalid", "Could not reach"), ("MYSQL_PORT", 1, "Could not reach"),
                              ("MYSQL_USER", "nobody", "refused")]:
        with monkeypatch.context() as patch:
            patch.setattr(config, name, value)
            with pytest.raises(StorageError, match=text) as error:
                database.migrate()
            assert str(value) not in str(error.value) or name == "MYSQL_PORT"


def test_v004_the_application_starts_without_mysql_and_recovers(small_map, empty_database, monkeypatch):
    state = AppState()
    with monkeypatch.context() as patch:
        patch.setattr(config, "MYSQL_PORT", 1)
        state.connect_database()
        assert "Could not reach" in state.database_problem
    state.connect_database()
    assert state.database_problem is None


def test_r022_values_are_never_part_of_the_sql(world):
    evil = ["' OR '1'='1", "x'; DROP TABLE accounts; -- ", "%", "\\", "%s", '"', "1; DELETE FROM accounts", "' UNION SELECT password_hash"]
    student = world.student()
    count = len(query("SELECT id FROM accounts"))
    for text in evil:
        accounts.update_profile(student, "STUDENT", text, SARA, text)
        row = world.row("accounts", student)
        assert (row["full_name"], row["home_label"]) == (text.strip(), text.strip())
        for load in (lambda t: admin.list_accounts(world.admin, "STUDENT", search=t), lambda t: admin.list_offers(world.admin, search=t),
                     lambda t: admin.list_requests(world.admin, search=t), lambda t: admin.list_bookings(world.admin, search=t),
                     lambda t: admin.audit_log(world.admin, t)):
            assert "$argon2" not in repr(load(text))
        assert [r["id"] for r in admin.list_accounts(world.admin, "STUDENT", search=text)] == [student]
        assert admin.list_accounts(world.admin, "STUDENT", status=text) == []
        with pytest.raises(UserError):
            accounts.login("STUDENT", text, text, text)
        with transaction() as db:
            db.run("DELETE FROM login_failures")
    assert len(query("SELECT id FROM accounts")) == count


# ---- backup ----

def test_r026_backup_holds_everything_and_a_broken_restore_saves_nothing(full, tmp_path):
    tables = backup.TABLES
    before = {table: query(f"SELECT * FROM {table} ORDER BY id") for table in tables}
    path = backup.save(tmp_path)
    content = json.loads(path.read_text(encoding="utf-8"))
    assert {table: len(content[table]) for table in tables} == {table: len(rows) for table, rows in before.items()}

    def empty():
        with transaction() as db:
            for table in TABLES:
                db.run(f"DELETE FROM {table}")
    empty()
    content["bookings"][0]["offer_id"] = 99999999
    broken = tmp_path / "broken.json"
    broken.write_text(json.dumps(content), encoding="utf-8")
    with pytest.raises(StorageError):
        backup.restore(broken)
    assert all(query(f"SELECT * FROM {table}") == [] for table in tables)          # not one row stayed
    content["migrations"] = ["other.sql"]
    broken.write_text(json.dumps(content), encoding="utf-8")
    with pytest.raises(StorageError, match="another version"):
        backup.restore(broken)
    assert backup.restore(path) == sum(map(len, before.values()))
    assert {table: query(f"SELECT * FROM {table} ORDER BY id") for table in tables} == before
    assert_consistent()


@pytest.mark.parametrize("text", ["", "not json", "[]", "{}", '{"migrations": 5}'])
def test_restore_of_a_damaged_file_gives_a_clear_message(empty_database, tmp_path, text):
    path = tmp_path / "damaged.json"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(StorageError):
        backup.restore(path)
    with pytest.raises(StorageError):
        backup.restore(tmp_path / "missing.json")


def test_times_are_stored_as_lahore_time(world):
    request = world.request(world.student())
    created = world.row("ride_requests", request)["created_at"]
    assert isinstance(created, datetime) and created.tzinfo is None and abs((now() - created).total_seconds()) < 30


def test_the_application_user_is_not_root():
    assert config.MYSQL_USER != "root"
    assert "root" not in query("SELECT CURRENT_USER() AS me")[0]["me"]


@pytest.mark.parametrize("errno, message", [(1040, "Too many connections"), (2003, "Can't connect to MySQL server on 'x' (10048)")])
def test_connect_waits_when_no_connection_is_free(world, monkeypatch, errno, message):
    """Found by the full test run: Windows had no free port for a moment after thousands of short connections."""
    real, tries = mysql.connector.connect, []

    def busy(**settings):
        tries.append(1)
        if len(tries) < 3:
            raise mysql.connector.Error(message, errno=errno)
        return real(**settings)
    monkeypatch.setattr(mysql.connector, "connect", busy)
    monkeypatch.setattr(database.time, "sleep", lambda seconds: None)
    assert world.row("accounts", world.admin)["role"] == "ADMIN" and len(tries) == 3


def test_connect_does_not_wait_when_mysql_is_off(world, monkeypatch):
    tries = []

    def off(**settings):
        tries.append(1)
        raise mysql.connector.Error("Can't connect to MySQL server on 'x' (10061)", errno=2003)
    monkeypatch.setattr(mysql.connector, "connect", off)
    with pytest.raises(StorageError, match="Could not reach"):
        world.row("accounts", world.admin)
    assert len(tries) == 1
