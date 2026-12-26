"""The formula the whole project rests on."""


def detour(driver_to_passenger: float, passenger_to_uet: float, driver_to_uet: float) -> float:
    """Return the extra metres the driver covers for this pickup. O(1)."""
    return driver_to_passenger + passenger_to_uet - driver_to_uet
