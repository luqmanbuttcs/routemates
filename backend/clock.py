"""The time in Lahore. A server can be in another time zone, so never use datetime.now() directly."""
from datetime import datetime, timedelta, timezone

PAKISTAN = timezone(timedelta(hours=5))   # Pakistan has no summer time


def now():
    """The current time in Lahore, without fractions, the way MySQL stores it."""
    return datetime.now(PAKISTAN).replace(tzinfo=None, microsecond=0)
