"""Rules that must be true in the database after every operation, whoever did it and in whatever order."""
from backend.storage.database import transaction

# Each query finds rows that break one rule. The right answer is always: no rows.
RULES = {
    "an open offer has exactly the seats that no accepted booking uses": """
        SELECT o.id FROM ride_offers o LEFT JOIN bookings b ON b.offer_id = o.id AND b.status = 'ACCEPTED'
        WHERE o.status IN ('ACTIVE', 'FULL') GROUP BY o.id HAVING MAX(o.seats_available) <> MAX(o.seats_offered) - COUNT(b.id)""",
    "accepted and completed bookings never exceed the offered seats": """
        SELECT o.id FROM ride_offers o JOIN bookings b ON b.offer_id = o.id AND b.status IN ('ACCEPTED', 'COMPLETED')
        GROUP BY o.id HAVING COUNT(*) > MAX(o.seats_offered)""",
    "an offer never has more seats than its vehicle": """
        SELECT o.id FROM ride_offers o JOIN vehicles v ON v.id = o.vehicle_id WHERE o.seats_offered > v.passenger_capacity""",
    "a motorcycle offer has one seat": """
        SELECT o.id FROM ride_offers o JOIN vehicles v ON v.id = o.vehicle_id
        WHERE v.category = 'MOTORCYCLE' AND o.seats_offered <> 1""",
    "a request is BOOKED exactly when one booking is ACCEPTED": """
        SELECT r.id FROM ride_requests r LEFT JOIN bookings b ON b.request_id = r.id AND b.status = 'ACCEPTED'
        GROUP BY r.id HAVING (MAX(r.status) = 'BOOKED') <> (COUNT(b.id) = 1)""",
    "a request is COMPLETED exactly when one booking is COMPLETED": """
        SELECT r.id FROM ride_requests r LEFT JOIN bookings b ON b.request_id = r.id AND b.status = 'COMPLETED'
        GROUP BY r.id HAVING (MAX(r.status) = 'COMPLETED') <> (COUNT(b.id) = 1)""",
    "a closed offer or request has no open booking": """
        SELECT b.id FROM bookings b JOIN ride_offers o ON o.id = b.offer_id JOIN ride_requests r ON r.id = b.request_id
        WHERE b.status IN ('PENDING', 'ACCEPTED')
        AND (o.status IN ('CANCELLED', 'COMPLETED') OR r.status IN ('CANCELLED', 'COMPLETED'))""",
    "a booking belongs to the student of its request, and never to the driver of the offer": """
        SELECT b.id FROM bookings b JOIN ride_requests r ON r.id = b.request_id JOIN ride_offers o ON o.id = b.offer_id
        WHERE b.student_id <> r.student_id OR b.student_id = o.driver_id""",
    "a stored match was within R and L": """
        SELECT b.id FROM bookings b JOIN ride_offers o ON o.id = b.offer_id
        WHERE b.status IN ('PENDING', 'ACCEPTED') AND (b.pickup_m > o.radius_m OR b.detour_m > o.detour_m)""",
    "an account that is not active has no open ride and no session": """
        SELECT a.id FROM accounts a WHERE a.status <> 'ACTIVE' AND (
            EXISTS (SELECT 1 FROM ride_offers o WHERE o.driver_id = a.id AND o.status IN ('ACTIVE', 'FULL'))
            OR EXISTS (SELECT 1 FROM ride_requests r WHERE r.student_id = a.id AND r.status IN ('ACTIVE', 'BOOKED'))
            OR EXISTS (SELECT 1 FROM sessions s WHERE s.account_id = a.id))""",
    "a driver has at most one current vehicle": """
        SELECT driver_id FROM vehicles WHERE status IN ('PENDING', 'ACTIVE') GROUP BY driver_id HAVING COUNT(*) > 1""",
    "there is at most one Admin": "SELECT 1 FROM accounts WHERE role = 'ADMIN' HAVING COUNT(*) > 1",
    "one email has one account": "SELECT email FROM accounts GROUP BY email HAVING COUNT(*) > 1",
}


def broken_rules():
    """The rules that are broken now, as a list of (rule, rows). An empty list is the right answer."""
    with transaction() as db:
        found = [(rule, db.all(sql)) for rule, sql in RULES.items()]
    return [(rule, rows) for rule, rows in found if rows]


def assert_consistent():
    assert broken_rules() == []
