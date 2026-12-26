"""Fill the database with made-up people and rides: .venv\\Scripts\\python -m backend.scripts.seed_demo

Create the Admin first. The script asks for one password for all demo accounts, uses the same services
as the website, and can run again: people who exist are kept. All names, emails and vehicles are
invented; nobody at UET starts in the year 2099.
"""
import getpass
from datetime import timedelta

from backend.clock import now
from backend.services import accounts, admin, checks, map_service, rides, vehicles
from backend.services.errors import UserError
from backend.storage import database

STUDENTS = [("Sara Demo", "Model Town"), ("Hamza Demo", "Gulberg"), ("Ayesha Demo", "Garden Town"),
            ("Bilal Demo", "Johar Town"), ("Maryam Demo", "Samanabad"), ("Usman Demo", "Shadman"),
            ("Zainab Demo", "Garhi Shahu"), ("Hassan Demo", "Wahdat Colony")]
DRIVERS = [("Ali Demo", "Johar Town", ("CAR", "Suzuki", "Alto", "White", "DEMO-101", 3), 3, 6, 4),
           ("Fatima Demo", "Askari X", ("CAR", "Toyota", "Corolla", "Silver", "DEMO-102", 4), 2, 5, 3),
           ("Omar Demo", "Model Town", ("MOTORCYCLE", "Honda", "CD 70", "Red", "DEMO-103", 1), 1, 5, 3),
           ("Hina Demo", "Wahdat Colony", ("MOTORCYCLE", "Yamaha", "YBR 125", "Black", "DEMO-104", 1), 1, 5, 4)]


def junction_of(area):
    """The junction for the middle of an area in areas.csv."""
    service = map_service.get()
    return service.snap(*service.area_position(area)).junction_id


def person(admin_id, number, name, password, vehicle=None):
    """The id of a demo account, which is created and approved when it does not exist."""
    email = f"2099cs{number:03d}@student.uet.edu.pk"
    with database.transaction() as db:
        found = db.one("SELECT id FROM accounts WHERE email = %s", (email,))
    if found:
        return found["id"], False
    if vehicle:
        names = ("category", "make", "model", "color", "plate", "capacity")
        account_id = accounts.register_driver(name, email, password, password, dict(zip(names, vehicle)))
    else:
        account_id = accounts.register_student(name, email, password, password)
    admin.change_status(admin_id, account_id, "approve", "Demo account")
    return account_id, True


def seed(password):
    """Create the people and, for new ones, one request or offer for tomorrow morning."""
    with database.transaction() as db:
        found = db.one("SELECT id FROM accounts WHERE role = 'ADMIN'")
    if found is None:
        raise UserError("Create the Admin first: python -m backend.scripts.create_admin")
    checks.password(password, password, "2099cs@student.uet.edu.pk")
    leaving = (now() + timedelta(days=1)).replace(hour=7, minute=30, second=0)
    new_people = 0
    for number, (name, area, vehicle, seats, radius, detour) in enumerate(DRIVERS, 101):
        account_id, new = person(found["id"], number, name, password, vehicle)
        if new and vehicles.current_vehicle(account_id):
            new_people += 1
            junction = junction_of(area)
            accounts.update_profile(account_id, "DRIVER", name, junction, area)
            rides.publish_offer(account_id, junction, area, leaving, seats, radius, detour)
    for number, (name, area) in enumerate(STUDENTS, 1):
        account_id, new = person(found["id"], number, name, password)
        if new:
            new_people += 1
            junction = junction_of(area)
            accounts.update_profile(account_id, "STUDENT", name, junction, area)
            rides.create_request(account_id, junction, area, leaving + timedelta(minutes=5 * (number % 4)))
    return new_people


def main():
    try:
        database.migrate()
        print("Demo accounts: 2099cs001 to 2099cs008 are Students, 2099cs101 to 2099cs104 are Drivers.")
        count = seed(getpass.getpass("One password for all demo accounts (it does not appear): "))
    except (UserError, database.StorageError) as error:
        raise SystemExit(str(error))
    print(f"{count} new demo people were added.")


if __name__ == "__main__":
    main()
