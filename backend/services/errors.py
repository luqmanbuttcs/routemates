"""Errors with a message that is meant for the visitor."""


class UserError(Exception):
    """Something the visitor can understand and usually fix, such as a wrong value."""


class AccessError(UserError):
    """This account may not do or see this."""
