"""Settings. The same code runs on the laptop and online; only these values differ.

Locally they come from the file .env (copy .env.example). On Railway they come from the
service's variables. The MYSQL names are the ones that Railway's MySQL service provides.
"""
import os
import re
from pathlib import Path

from dotenv import load_dotenv

PROJECT_FOLDER = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_FOLDER / ".env")   # does not replace variables that are already set


def whole_number(name, default, largest):
    """A whole number from 1 to largest. A wrong value stops the start with a clear message."""
    value = os.getenv(name) or default
    if not value.isascii() or not value.isdigit() or not 1 <= int(value) <= largest:
        raise SystemExit(f"The setting {name} must be a whole number from 1 to {largest}.")
    return int(value)


def yes_or_no(name, default):
    value = (os.getenv(name) or default).strip().lower()
    if value not in ("yes", "no"):
        raise SystemExit(f"The setting {name} must be yes or no.")
    return value == "yes"


def pattern(name, default):
    value = os.getenv(name) or default
    try:
        re.compile(value)
    except re.error as error:
        raise SystemExit(f"The setting {name} is not a valid regular expression: {error}.") from None
    return value


# Web server
APP_HOST = os.getenv("APP_HOST", "127.0.0.1")
APP_PORT = whole_number("PORT", "8080", 65535)
STORAGE_SECRET = os.getenv("STORAGE_SECRET", "")             # signs the browser cookie
COOKIE_SECURE = yes_or_no("COOKIE_SECURE", "no")             # "yes" online, where the address is https
CLIENT_IP_HEADER = os.getenv("CLIENT_IP_HEADER", "")         # "X-Real-IP" on Railway, empty on the laptop

# MySQL
MYSQL_HOST = os.getenv("MYSQLHOST", "localhost")
MYSQL_PORT = whole_number("MYSQLPORT", "3306", 65535)
MYSQL_USER = os.getenv("MYSQLUSER", "routemates")
MYSQL_PASSWORD = os.getenv("MYSQLPASSWORD", "")
MYSQL_DATABASE = os.getenv("MYSQLDATABASE", "routemates")

# Map and benchmark files
DATA_FOLDER = Path(os.getenv("ROUTEMATES_DATA_DIR", PROJECT_FOLDER / "backend" / "data"))

# Who may register. The address is made lowercase before it is compared.
STUDENT_EMAIL_PATTERN = pattern("STUDENT_EMAIL_PATTERN", r"^[0-9]{4}cs[0-9]{3}@student\.uet\.edu\.pk$")
STUDENT_EMAIL_EXAMPLE = os.getenv("STUDENT_EMAIL_EXAMPLE", "2025cs999@student.uet.edu.pk")

# Login
SESSION_HOURS = 8                 # after this everybody signs in again
SESSION_IDLE_MINUTES = 60         # signed out after this long without opening a page
LOGIN_WINDOW_MINUTES = 15
MAX_FAILURES_PER_EMAIL = 5        # within the window
MAX_FAILURES_PER_ADDRESS = 30     # higher, because a whole hostel can share one address

# Matching and rides
DEFAULT_RADIUS_METRES = 4000
DEFAULT_DETOUR_METRES = 2000
MAX_RADIUS_METRES = 30000
MAX_DETOUR_METRES = 30000
MAX_CAR_PASSENGERS = whole_number("MAX_CAR_PASSENGERS", "7", 14)   # the database allows at most 14
TIME_WINDOW_MINUTES = 30          # a ride and a request match when they leave at most this far apart
TRIP_GAP_MINUTES = 60             # one person cannot plan two trips closer together than this
MAX_DAYS_AHEAD = 30
MAX_HOME_OFFSET_METRES = 1000     # a place farther than this from every junction is off the map
