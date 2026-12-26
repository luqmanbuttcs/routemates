"""Registration, login, sessions and the check that every protected action starts with."""
import hashlib
import logging
import secrets
import threading
from datetime import timedelta

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from backend import config
from backend.clock import now
from backend.services import checks, vehicles
from backend.services.errors import AccessError, UserError
from backend.storage.database import DuplicateError, retry_when_busy, transaction

ROLE_NAMES = {"STUDENT": "Student", "DRIVER": "Driver", "ADMIN": "Admin"}
WAITING_MESSAGES = {
    "PENDING_APPROVAL": "Your account is waiting for approval by the Admin.",
    "REJECTED": "The Admin did not approve this account.",
    "SUSPENDED": "This account is suspended. Contact the Admin.",
    "DEACTIVATED": "This account is closed. Contact the Admin.",
}
WRONG_LOGIN = "The email or the password is wrong."

log = logging.getLogger("routemates")       # ids only, never an email, a password or a token

# Argon2id with 19 MB of memory, 2 rounds and 1 thread, as OWASP recommends for small servers.
hasher = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1)
hashing = threading.BoundedSemaphore(4)      # many logins at once must not use up the server's memory


def hash_password(password):
    with hashing:
        return hasher.hash(password)


UNKNOWN_ACCOUNT_HASH = hash_password(secrets.token_urlsafe(16))


def password_fits(password_hash, password):
    """Compare a password with a saved hash."""
    with hashing:
        try:
            return hasher.verify(password_hash, (password or "")[:128])
        except (VerificationError, InvalidHashError, UnicodeEncodeError):
            return False


# ---- registration ----

def insert_account(db, email, password, full_name, role, status):
    try:
        account_id = db.run(
            "INSERT INTO accounts (email, password_hash, full_name, role, status, created_at, updated_at) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (email, hash_password(password), full_name, role, status, now(), now()))
        db.event(f"account {account_id} registered as {role}")
        return account_id
    except DuplicateError as error:
        if error.rule == "only_one_admin":
            raise UserError("There is already an Admin account.") from None
        raise UserError("This email already has an account. One email can be a Student or a Driver, "
                        "not both.") from None


@retry_when_busy
def register_student(full_name, email, password, repeated):
    """Create a Student account that waits for the Admin. Returns its id."""
    full_name = checks.text(full_name, "your full name", 100)
    email = checks.student_email(email)
    checks.password(password, repeated, email)
    with transaction() as db:
        return insert_account(db, email, password, full_name, "STUDENT", "PENDING_APPROVAL")


@retry_when_busy
def register_driver(full_name, email, password, repeated, vehicle):
    """Create a Driver account with its vehicle. Both wait for the Admin, and both are saved or neither."""
    full_name = checks.text(full_name, "your full name", 100)
    email = checks.student_email(email)
    checks.password(password, repeated, email)
    vehicle = checks.vehicle(**vehicle)
    with transaction() as db:
        account_id = insert_account(db, email, password, full_name, "DRIVER", "PENDING_APPROVAL")
        vehicles.insert_vehicle(db, account_id, vehicle)
        return account_id


# ---- login and sessions ----

def token_hash(token):
    return hashlib.sha256(token.encode(errors="replace")).hexdigest()


@retry_when_busy
def note_attempt(email, address):
    """Count this attempt as a failure before the password is checked. A correct password removes it.

    Counting first means that many attempts at the same moment cannot slip past the limit.
    """
    with transaction() as db:
        db.run("INSERT INTO login_failures (email, address, attempted_at) VALUES (%s, %s, %s)",
               (email, address, now()))


@retry_when_busy
def check_attempts(email, address):
    """Stop when this email or this address had too many failures. Old ones are deleted."""
    since = now() - timedelta(minutes=config.LOGIN_WINDOW_MINUTES)
    with transaction() as db:
        db.run("DELETE FROM login_failures WHERE attempted_at < %s", (since,))
        by_email = db.value("SELECT COUNT(*) AS n FROM login_failures WHERE email = %s", (email,))
        by_address = db.value("SELECT COUNT(*) AS n FROM login_failures WHERE address = %s", (address,))
    if by_email > config.MAX_FAILURES_PER_EMAIL or by_address > config.MAX_FAILURES_PER_ADDRESS:
        log.warning("login blocked: %s failures for the email, %s for the address", by_email, by_address)
        raise UserError(f"Too many wrong logins. Wait {config.LOGIN_WINDOW_MINUTES} minutes and try again.")


def login(role, email, password, address="unknown"):
    """Check the email and password for one portal. Returns the secret token of a new session."""
    email = checks.storable(email).strip().lower()[:190]
    address = checks.storable(address)[:64]
    note_attempt(email, address)
    check_attempts(email, address)
    with transaction() as db:
        account = db.one("SELECT * FROM accounts WHERE email = %s", (email,))
    # An unknown email takes as long as a wrong password, so the time does not reveal who has an account.
    fits = password_fits(account["password_hash"] if account else UNKNOWN_ACCOUNT_HASH, password)
    if account is None or not fits:
        log.warning("login failed: %s", f"wrong password for account {account['id']}" if account else "unknown email")
        raise UserError(WRONG_LOGIN)
    return open_session(role, account["id"])


@retry_when_busy
def open_session(role, account_id):
    """The password was right. Look at the account once more and save a new session. Returns its token."""
    with transaction() as db:
        account = db.one("SELECT * FROM accounts WHERE id = %s FOR SHARE", (account_id,))
        db.run("DELETE FROM login_failures WHERE email = %s", (account["email"],))
        if account["role"] != role:
            log.warning("login refused: account %s is not a %s", account_id, role)
            raise UserError(f"This is a {ROLE_NAMES[account['role']]} account. Use the "
                            f"{ROLE_NAMES[account['role']]} Portal.")
        if account["status"] != "ACTIVE":
            log.warning("login refused: account %s is %s", account_id, account["status"])
            raise UserError(WAITING_MESSAGES[account["status"]])
        token = secrets.token_urlsafe(32)
        db.run("DELETE FROM sessions WHERE expires_at < %s", (now(),))
        db.run("INSERT INTO sessions (token_hash, account_id, created_at, last_seen, expires_at) "
               "VALUES (%s, %s, %s, %s, %s)",
               (token_hash(token), account["id"], now(), now(), now() + timedelta(hours=config.SESSION_HOURS)))
        db.event(f"account {account_id} logged in as {role}")
    return token


def account_of_session(token):
    """The active account behind a token, or None when the session has ended for any reason."""
    if not token:
        return None
    idle_since = now() - timedelta(minutes=config.SESSION_IDLE_MINUTES)
    with transaction() as db:
        account = db.one(
            "SELECT a.id, a.email, a.full_name, a.role, a.status, a.home_junction_id, a.home_label, s.last_seen, "
            "(SELECT COUNT(*) FROM notifications n WHERE n.account_id = a.id AND n.read_at IS NULL) AS unread "
            "FROM sessions s JOIN accounts a ON a.id = s.account_id "
            "WHERE s.token_hash = %s AND s.expires_at > %s AND s.last_seen > %s AND a.status = 'ACTIVE'",
            (token_hash(token), now(), idle_since))
        if account is None:
            return None
        if now() - account["last_seen"] > timedelta(minutes=1):     # not a write for every click
            db.run("UPDATE sessions SET last_seen = %s WHERE token_hash = %s", (now(), token_hash(token)))
    account["registration"] = checks.registration_of(account["email"])
    return account


def logout(token):
    """End this session in the database, so that a copied cookie is useless too."""
    if token:
        with transaction() as db:
            db.run("DELETE FROM sessions WHERE token_hash = %s", (token_hash(token),))


def end_sessions(db, account_id, except_token=None):
    """Sign an account out on every device, or on every device but this one."""
    keep = token_hash(except_token) if except_token else ""
    db.run("DELETE FROM sessions WHERE account_id = %s AND token_hash <> %s", (account_id, keep))


# ---- permission ----

def require(db, account_id, role, lock="SHARE"):
    """Read the account again inside this transaction and stop unless it is active and has this role.

    Every protected action starts with this, so a hidden button is never the only protection. The lock
    keeps the account as it is until the action is saved: the Admin cannot suspend it halfway.
    lock="UPDATE" also makes two actions of the same account wait for each other.
    """
    account = db.one(f"SELECT * FROM accounts WHERE id = %s FOR {'UPDATE' if lock == 'UPDATE' else 'SHARE'}",
                     (account_id,))
    if account is None or account["role"] != role:
        log.warning("access denied: account %r is not a %s", account_id, role)
        raise AccessError(f"Only a {ROLE_NAMES[role]} may do this.")
    if account["status"] != "ACTIVE":
        log.warning("access denied: account %s is %s", account_id, account["status"])
        raise AccessError(WAITING_MESSAGES[account["status"]])
    return account


# ---- the account's own profile ----

@retry_when_busy
def update_profile(account_id, role, full_name, home_junction_id=None, home_label=None):
    """Change the name and the usual place. The email, the role and the status cannot be changed here."""
    from backend.services import map_service
    full_name = checks.text(full_name, "your full name", 100)
    if home_junction_id is not None:
        map_service.get().usable_vertex(home_junction_id)
        home_label = checks.text(home_label, "a name for the place", 120)
    else:
        home_label = None
    with transaction() as db:
        require(db, account_id, role, lock="UPDATE")
        db.run("UPDATE accounts SET full_name = %s, home_junction_id = %s, home_label = %s, updated_at = %s "
               "WHERE id = %s", (full_name, home_junction_id, home_label, now(), account_id))


@retry_when_busy
def change_password(account_id, role, current, password, repeated, token=None):
    """Change the password and sign out every other device."""
    with transaction() as db:
        account = require(db, account_id, role, lock="UPDATE")
        if not password_fits(account["password_hash"], current):
            raise UserError("The current password is wrong.")
        checks.password(password, repeated, account["email"])
        db.run("UPDATE accounts SET password_hash = %s, updated_at = %s WHERE id = %s",
               (hash_password(password), now(), account_id))
        end_sessions(db, account_id, except_token=token)
        db.event(f"account {account_id} changed the password")
