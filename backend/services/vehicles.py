"""Cars and motorcycles. Each driver has one current vehicle; older ones stay as history."""
from backend.clock import now
from backend.services import checks
from backend.services.errors import UserError
from backend.storage.database import DuplicateError, retry_when_busy, transaction

CATEGORY_NAMES = {"CAR": "Car", "MOTORCYCLE": "Motorcycle"}


def insert_vehicle(db, driver_id, vehicle):
    """Save a checked vehicle. It waits for the Admin."""
    try:
        return db.run(
            "INSERT INTO vehicles (driver_id, category, make, model, color, registration_number, "
            "passenger_capacity, status, created_at) VALUES (%s, %s, %s, %s, %s, %s, %s, 'PENDING', %s)",
            (driver_id, vehicle["category"], vehicle["make"], vehicle["model"], vehicle["color"],
             vehicle["registration_number"], vehicle["passenger_capacity"], now()))
    except DuplicateError as error:
        if error.rule == "one_current_owner_per_plate":
            raise UserError("Another driver already uses this vehicle registration number.") from None
        raise UserError("You already have a current vehicle.") from None


def vehicles_of(driver_id):
    """All vehicles of a driver, the newest first."""
    with transaction() as db:
        return db.all("SELECT * FROM vehicles WHERE driver_id = %s ORDER BY id DESC", (driver_id,))


def current_vehicle(driver_id):
    """The vehicle that is active or waits for approval, or None."""
    with transaction() as db:
        return db.one("SELECT * FROM vehicles WHERE current_driver = %s", (driver_id,))


@retry_when_busy
def replace_vehicle(driver_id, **values):
    """Retire the current vehicle and register another one. Also used to correct a detail.

    Refused while the driver has an open offer, because passengers booked that vehicle. The new one
    waits for the Admin.
    """
    from backend.services.accounts import require
    vehicle = checks.vehicle(**values)
    with transaction() as db:
        require(db, driver_id, "DRIVER", lock="UPDATE")
        if db.one("SELECT id FROM ride_offers WHERE driver_id = %s AND status IN ('ACTIVE', 'FULL') LIMIT 1",
                  (driver_id,)):
            raise UserError("Complete or cancel your open ride offers first. Passengers chose them for this vehicle.")
        db.run("UPDATE vehicles SET status = 'RETIRED', retired_at = %s WHERE current_driver = %s", (now(), driver_id))
        return insert_vehicle(db, driver_id, vehicle)
