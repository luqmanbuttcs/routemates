"""The Admin's work, the audit log, and the rules inside MySQL itself."""
import mysql.connector
import pytest

from backend import config
from backend.services import accounts, admin, map_service, rides
from backend.services.errors import AccessError, UserError
from backend.storage import database, map_files
from backend.tests.app.conftest import PASSWORD, write_csv


def test_dashboard_counts_real_rows(world):
    driver = world.driver()
    world.driver(approved=False)
    offer = world.offer(driver)
    world.booking(driver, offer)
    world.booking(driver, offer, accepted=False)
    suspended = world.student()
    admin.change_status(world.admin, suspended, "suspend", "Test")
    assert admin.dashboard(world.admin) == {
        "students": 3, "drivers": 2, "pending_students": 0, "pending_drivers": 1, "pending_vehicles": 0, "active_offers": 1,
        "active_requests": 1, "pending_bookings": 1, "confirmed_bookings": 1, "completed_rides": 0,
        "suspended_accounts": 1}


def test_account_steps_and_audit_log(world):
    student = world.student(approved=False)
    with pytest.raises(UserError, match="Enter a reason"):
        admin.change_status(world.admin, student, "reject")
    admin.change_status(world.admin, student, "reject", "Unknown person")
    with pytest.raises(UserError, match="cannot suspend"):
        admin.change_status(world.admin, student, "suspend", "Test")
    admin.change_status(world.admin, student, "approve")
    log = admin.audit_log(world.admin)
    assert [(row["action"], row["record_id"], row["reason"]) for row in log] == [
        ("APPROVE_ACCOUNT", student, ""), ("REJECT_ACCOUNT", student, "Unknown person")]
    assert log[0]["admin_email"] == "admin@example.com"


def test_suspending_a_driver_frees_the_students(world):
    driver = world.driver()
    offer = world.offer(driver)
    _, request, booking = world.booking(driver, offer)
    admin.change_status(world.admin, driver, "suspend", "Complaint")
    assert world.row("ride_offers", offer)["status"] == "CANCELLED"
    assert world.row("bookings", booking)["status"] == "CANCELLED"
    assert world.row("ride_requests", request)["status"] == "ACTIVE"


def test_role_change_needs_closed_rides_and_keeps_history(world):
    driver = world.driver()
    offer = world.offer(driver)
    with pytest.raises(UserError, match="open rides"):
        admin.change_role(world.admin, driver, "Wrong portal")
    rides.cancel_offer(driver, offer)
    admin.change_role(world.admin, driver, "Wrong portal")
    assert world.row("accounts", driver)["role"] == "STUDENT"
    assert world.row("ride_offers", offer)["driver_id"] == driver
    assert world.request(driver)
    with pytest.raises(AccessError):
        world.offer(driver)


def test_admin_cancels_records_with_a_reason(world):
    driver = world.driver()
    offer = world.offer(driver)
    _, request, booking = world.booking(driver, offer)
    admin.cancel_record(world.admin, "booking", booking, "Dispute")
    assert world.row("ride_offers", offer)["seats_available"] == 3
    admin.cancel_record(world.admin, "request", request, "Dispute")
    admin.cancel_record(world.admin, "offer", offer, "Dispute")
    assert {row["action"] for row in admin.audit_log(world.admin, "Dispute")} == {
        "CANCEL_BOOKING", "CANCEL_REQUEST", "CANCEL_OFFER"}
    assert [row["how_many"] for row in admin.activity(world.admin, driver)] == [1]


def test_reset_password_of_a_student(world):
    student = world.student()
    email = world.row("accounts", student)["email"]
    token = accounts.login("STUDENT", email, PASSWORD)
    temporary = admin.reset_password(world.admin, student, "Forgot it")
    assert accounts.account_of_session(token) is None
    with pytest.raises(UserError):
        accounts.login("STUDENT", email, PASSWORD)
    assert accounts.login("STUDENT", email, temporary)
    log = admin.audit_log(world.admin)
    assert log[0]["action"] == "RESET_PASSWORD" and temporary not in repr(log)
    with pytest.raises(UserError):
        admin.reset_password(world.admin, world.admin, "x")


def test_only_the_admin_can_use_admin_actions(world):
    student, driver = world.student(), world.driver()
    for person in (student, driver, 0, None):
        for attempt in (lambda: admin.dashboard(person), lambda: admin.audit_log(person),
                        lambda: admin.list_accounts(person, "STUDENT"), lambda: admin.list_offers(person),
                        lambda: admin.list_requests(person), lambda: admin.list_bookings(person),
                        lambda: admin.activity(person, student), lambda: admin.decide_vehicle(person, 1, True),
                        lambda: admin.change_status(person, student, "suspend", "x"),
                        lambda: admin.change_role(person, student, "x"),
                        lambda: admin.reset_password(person, student, "x"),
                        lambda: admin.cancel_record(person, "offer", 1, "x")):
            with pytest.raises(AccessError):
                attempt()
    with pytest.raises(UserError):
        admin.change_status(world.admin, world.admin, "suspend", "x")       # the Admin cannot lock itself out


def test_lists_hide_password_hashes(world):
    driver = world.driver()
    world.booking(driver, world.offer(driver))
    for rows in (admin.list_accounts(world.admin, "DRIVER"), admin.list_offers(world.admin),
                 admin.list_requests(world.admin), admin.list_bookings(world.admin), admin.audit_log(world.admin)):
        assert rows and "$argon2" not in repr(rows)


def test_search_and_filter(world):
    world.student("Sara Khan")
    world.student("100% Real", approved=False)
    names = [row["full_name"] for row in admin.list_accounts(world.admin, "STUDENT", search="sara")]
    assert names == ["Sara Khan"]
    assert [row["full_name"] for row in admin.list_accounts(world.admin, "STUDENT", search="%")] == ["100% Real"]
    assert len(admin.list_accounts(world.admin, "STUDENT", status="PENDING_APPROVAL")) == 1


# ---- MySQL refuses wrong rows even without our code ----

def test_database_rules(world):
    driver = world.driver()
    offer = world.offer(driver)
    student, request, booking = world.booking(driver, offer)
    vehicle = world.row("ride_offers", offer)["vehicle_id"]
    refused = [
        ("UPDATE accounts SET role = 'BOSS' WHERE id = %s", student),
        ("UPDATE accounts SET role = 'ADMIN' WHERE id = %s", student),
        ("UPDATE accounts SET status = 'MAYBE' WHERE id = %s", student),
        ("UPDATE accounts SET email = 'BIG@student.uet.edu.pk' WHERE id = %s", student),
        ("UPDATE vehicles SET category = 'MOTORCYCLE' WHERE id = %s", vehicle),          # it has 3 seats
        ("UPDATE ride_offers SET seats_available = 4 WHERE id = %s", offer),
        ("UPDATE ride_offers SET seats_available = -1 WHERE id = %s", offer),
        ("UPDATE ride_offers SET seats_available = 0 WHERE id = %s", offer),             # then it must be FULL
        ("UPDATE ride_offers SET driver_id = driver_id + 1 WHERE id = %s", offer),
        ("UPDATE bookings SET status = 'LOST' WHERE id = %s", booking),
        ("UPDATE bookings SET student_id = student_id - 1 WHERE id = %s", booking),
        ("INSERT INTO bookings (offer_id, request_id, student_id, status, pickup_m, to_uet_m, detour_m, created_at, "
         "updated_at) SELECT offer_id, request_id, student_id, 'PENDING', 1, 1, 1, created_at, updated_at "
         "FROM bookings WHERE id = %s", booking),
        ("DELETE FROM accounts WHERE id = %s", driver),                                  # history needs it
        ("DELETE FROM vehicles WHERE id = %s", vehicle),
        ("DELETE FROM ride_offers WHERE id = %s", offer),
        ("DELETE FROM ride_requests WHERE id = %s", request),
    ]
    for sql, record_id in refused:
        with pytest.raises(database.StorageError):
            with database.transaction() as db:
                db.run(sql, (record_id,))
            pytest.fail(f"MySQL accepted: {sql}")


def test_a_failed_transaction_leaves_nothing(world):
    with pytest.raises(ZeroDivisionError):
        with database.transaction() as db:
            accounts.insert_account(db, "2099cs900@student.uet.edu.pk", PASSWORD, "Lost", "STUDENT", "ACTIVE")
            raise ZeroDivisionError
    assert admin.list_accounts(world.admin, "STUDENT") == []


def test_migrations_run_once(world):
    assert database.migrate() == []
    with database.transaction() as db:
        assert db.value("SELECT COUNT(*) AS n FROM schema_migrations") == len(list(database.MIGRATIONS.glob("*.sql")))


def test_records_survive_a_new_connection(world):
    offer = world.offer(world.driver())
    connection = mysql.connector.connect(host=config.MYSQL_HOST, port=config.MYSQL_PORT, user=config.MYSQL_USER,
                                         password=config.MYSQL_PASSWORD, database=config.MYSQL_DATABASE)
    cursor = connection.cursor()
    cursor.execute("SELECT departure_at FROM ride_offers WHERE id = %s", (offer,))
    assert cursor.fetchone() == (world.departure,)
    connection.close()


def test_clear_messages_when_mysql_is_not_available(monkeypatch):
    monkeypatch.setattr(config, "MYSQL_PORT", 1)
    with pytest.raises(database.StorageError, match="Could not reach"):
        database.migrate()


def test_clear_message_for_a_wrong_password(empty_database, monkeypatch):
    monkeypatch.setattr(config, "MYSQL_PASSWORD", "wrong")
    with pytest.raises(database.StorageError, match="refused the user name or password") as error:
        database.migrate()
    assert "wrong'" not in str(error.value)


# ---- map files ----

def test_snap_and_routes(small_map):
    place = small_map.snap(31.4720, 74.3562)
    assert place.junction_id == 100 and place.metres < 20
    assert small_map.metres_to_uet(100) == 14000
    assert small_map.route_points(100)[-1] == small_map.position(small_map.road_map.uet)
    with pytest.raises(UserError, match="within 1 km"):
        small_map.snap(30, 70)
    with pytest.raises(UserError, match="within 1 km"):
        small_map.snap(31.46838, 74.37)         # the only junction nearby has no road to UET


@pytest.mark.parametrize("change", ["missing", "total", "unknown junction"])
def test_broken_map_files_are_refused(map_folder, change):
    if change == "missing":
        (map_folder / "nodes.csv").unlink()
    elif change == "total":
        write_csv(map_folder / "map_info.csv", ["key", "value"], [["uet_id", 104], ["junctions", 3]])
    else:
        with open(map_folder / "edges.csv", "a", encoding="utf-8") as file:
            file.write("100,555,10,,primary,1 1;2 2\n")
    with pytest.raises(map_files.MapFileError):
        map_files.read_map_files()


def test_bfs_must_agree_with_the_export(map_folder):
    text = (map_folder / "map_info.csv").read_text().replace("cannot_reach_uet,1", "cannot_reach_uet,2")
    (map_folder / "map_info.csv").write_text(text)
    with pytest.raises(map_files.MapFileError, match="BFS found 1"):
        map_service.load()
