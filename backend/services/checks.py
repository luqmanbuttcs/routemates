"""Check what people type. The pages help, but these functions decide.

Each function returns the clean value or raises UserError.
"""
import math
import re
from datetime import datetime, timedelta

from backend import config
from backend.clock import PAKISTAN, now
from backend.services.errors import UserError

PLATE_PATTERN = re.compile(r"[A-Z0-9]+(?:[ -][A-Z0-9]+)*")


def text(value, name, longest):
    """A text that is not empty and has no line breaks or other invisible characters."""
    clean = " ".join(str(value or "")[:10_000].split())
    if not clean:
        raise UserError(f"Enter {name}.")
    if len(clean) > longest:
        raise UserError(f"Use at most {longest} characters for {name}.")
    if not clean.isprintable():
        raise UserError(f"Use only normal characters for {name}.")
    return clean


def storable(value):
    """Any typed text as one that MySQL can save. Halves of characters, which only a changed request sends, become ?."""
    return str(value or "").encode(errors="replace").decode()


def student_email(value):
    """The address in lowercase, if it has the format of UET Computer Science students."""
    email = str(value or "").strip().lower()
    if len(email) > 190 or not re.fullmatch(config.STUDENT_EMAIL_PATTERN, email):
        raise UserError(f"Use your UET Computer Science email, like {config.STUDENT_EMAIL_EXAMPLE}.")
    return email


def registration_of(email):
    """2025cs999@student.uet.edu.pk becomes 2025-CS-999."""
    name = email.split("@")[0]
    parts = re.fullmatch(r"([0-9]{4})([a-z]+)([0-9]+)", name)
    return "-".join(parts.groups()).upper() if parts else name.upper()


def password(value, repeated, email):
    """A password with 8 to 128 characters, a letter and a number, that is not just the email name."""
    value = value or ""
    if not 8 <= len(value) <= 128:
        raise UserError("Use 8 to 128 characters for the password.")
    if not any(letter.isalpha() for letter in value) or not any(letter.isdigit() for letter in value):
        raise UserError("Use at least one letter and one number in the password.")
    if any("\ud800" <= letter <= "\udfff" for letter in value):       # half of a character, only from a changed request
        raise UserError("Use only normal characters in the password.")
    if email.split("@")[0] in value.lower():
        raise UserError("Do not use your email name in the password.")
    if value != repeated:
        raise UserError("The two passwords are not the same.")
    return value


def whole_number(value, name, smallest, largest):
    """A whole number from smallest to largest."""
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        number = math.nan
    if not math.isfinite(number) or number != int(number) or not smallest <= number <= largest:
        raise UserError(f"{name} must be a whole number from {smallest} to {largest}.")
    return int(number)


def metres(kilometres, name, largest):
    """Whole metres. round() is used because int(2.01 * 1000) would give 2009."""
    try:
        number = float(kilometres)
    except (TypeError, ValueError, OverflowError):
        number = math.nan
    if not math.isfinite(number) or not 0 <= number * 1000 <= largest:
        raise UserError(f"{name} must be a number from 0 to {largest // 1000} km.")
    return round(number * 1000)


def departure(value):
    """A time in the future, but not too far away. A time with a time zone is changed to Lahore time."""
    if not isinstance(value, datetime):
        raise UserError("Choose a date and a time.")
    if value.tzinfo is not None:
        try:
            value = value.astimezone(PAKISTAN)
        except OverflowError:       # the first and the last day that Python knows
            raise UserError("Choose a date and a time.") from None
    value = value.replace(second=0, microsecond=0, tzinfo=None)
    if value <= now():
        raise UserError("Choose a departure time in the future.")
    if value > now() + timedelta(days=config.MAX_DAYS_AHEAD):
        raise UserError(f"Choose a departure within the next {config.MAX_DAYS_AHEAD} days.")
    return value


def vehicle(category, make, model, color, plate, capacity):
    """The six values of a vehicle as a dict."""
    if category not in ("CAR", "MOTORCYCLE"):
        raise UserError("Choose car or motorcycle.")
    plate = text(plate, "the vehicle registration number", 20).upper()
    if not PLATE_PATTERN.fullmatch(plate):
        raise UserError("Write the vehicle registration number with letters and numbers, like LEA-1234.")
    if category == "MOTORCYCLE":
        if capacity not in (None, "", 1):
            raise UserError("A motorcycle can take exactly one passenger.")
        capacity = 1
    else:
        capacity = whole_number(capacity, "The number of passenger seats", 1, config.MAX_CAR_PASSENGERS)
    return {"category": category, "make": text(make, "the make", 40), "model": text(model, "the model", 40),
            "color": text(color, "the color", 30), "registration_number": plate, "passenger_capacity": capacity}
