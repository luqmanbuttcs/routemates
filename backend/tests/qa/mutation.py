"""Mutation testing: put one small mistake into the code and see whether a test notices it.

    .venv\\Scripts\\python -m backend.tests.qa.mutation dsa        every possible small mistake in the DSA code
    .venv\\Scripts\\python -m backend.tests.qa.mutation services   chosen mistakes in login, permission, matching, booking

All mistakes are made in a temporary copy of the project, so the real files never change. The result goes to
docs/testing/evidence/mutation-<name>.csv. "dsa" needs no database. "services" uses ROUTEMATES_TEST_DATABASE and
the databases with 2 and 3 added to that name.
"""
import ast
import csv
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from queue import Queue
from threading import Lock

from backend.config import PROJECT_FOLDER

SECONDS = 150           # a test run that takes longer hangs in an endless loop: the mistake was noticed
DSA_TESTS = ["backend/tests/dsa", "backend/tests/qa/test_dsa_contracts.py", "backend/tests/qa/test_dsa_properties.py",
             "backend/tests/qa/test_dsa_mutants.py"]
COMPARE = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq,
           ast.Is: ast.IsNot, ast.IsNot: ast.Is, ast.In: ast.NotIn, ast.NotIn: ast.In}
CALCULATE = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Add, ast.Div: ast.Mult, ast.FloorDiv: ast.Mult,
             ast.Mod: ast.FloorDiv, ast.Pow: ast.Mult}


# ---- every small mistake in one file ----

def places(tree):
    """(node, number of the change) for each change that can be made in this file."""
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Compare) and type(node.ops[0]) in COMPARE:
            found.append((node, "compare"))
        elif isinstance(node, (ast.BinOp, ast.AugAssign)) and type(node.op) in CALCULATE:
            found.append((node, "calculate"))
        elif isinstance(node, ast.BoolOp):
            found.append((node, "and/or"))
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            found.append((node, "not"))
        elif isinstance(node, ast.Constant) and type(node.value) in (int, float):
            found.append((node, "number"))
        elif isinstance(node, ast.Constant) and isinstance(node.value, bool):
            found.append((node, "true/false"))
        elif isinstance(node, (ast.Continue, ast.Break)):
            found.append((node, "continue/break"))
        elif isinstance(node, ast.Raise):
            found.append((node, "no error"))
    return found


def change(tree, number):
    """Make change number in the tree. Returns (line, description)."""
    node, kind = places(tree)[number]
    before = ast.unparse(node)
    if kind == "compare":
        node.ops[0] = COMPARE[type(node.ops[0])]()
    elif kind == "calculate":
        node.op = CALCULATE[type(node.op)]()
    elif kind == "and/or":
        node.op = ast.Or() if isinstance(node.op, ast.And) else ast.And()
    elif kind == "number":
        node.value += 1
    elif kind == "true/false":
        node.value = not node.value
    else:
        for parent in ast.walk(tree):
            for field, value in ast.iter_fields(parent):
                if value is node:                               # "not x" becomes "x"
                    setattr(parent, field, node.operand)
                elif isinstance(value, list) and node in value:
                    value[value.index(node)] = node.operand if kind == "not" else ast.Pass()
        return node.lineno, f"{before}  ->  {ast.unparse(node.operand) if kind == 'not' else 'pass'}"
    return node.lineno, f"{before}  ->  {ast.unparse(node)}"


def dsa_mistakes():
    """(file, line, description, new text of the file)"""
    for folder in ("core", "algorithms", "matching"):
        for path in sorted((PROJECT_FOLDER / "backend" / folder).glob("*.py")):
            text = path.read_text(encoding="utf-8")
            for number in range(len(places(ast.parse(text)))):
                tree = ast.parse(text)
                line, description = change(tree, number)
                yield path.relative_to(PROJECT_FOLDER), line, description, ast.unparse(tree), DSA_TESTS


# ---- chosen mistakes in the services ----

S = "backend/services/"
ACCOUNT_TESTS = ["backend/tests/qa/test_account_rules.py", "backend/tests/app/test_accounts.py", "backend/tests/qa/test_permissions.py"]
RIDE_TESTS = ["backend/tests/app/test_rides.py", "backend/tests/qa/test_lifecycles.py", "backend/tests/qa/test_matching_rules.py",
              "backend/tests/qa/test_permissions.py", "backend/tests/qa/test_concurrency.py", "backend/tests/qa/test_guards.py"]
ADMIN_TESTS = ["backend/tests/app/test_admin_and_storage.py", "backend/tests/qa/test_permissions.py",
               "backend/tests/qa/test_account_rules.py", "backend/tests/qa/test_lifecycles.py", "backend/tests/qa/test_guards.py"]
CHOSEN = [
    ("accounts.py", 'if account is None or account["role"] != role:', "if account is None:", ACCOUNT_TESTS),
    ("accounts.py", 'if account["status"] != "ACTIVE":\n        log.warning("access', 'if False:\n        log.warning("access', ACCOUNT_TESTS),
    ("accounts.py", "if account is None or not fits:", "if account is None:", ACCOUNT_TESTS),
    ("accounts.py", 'if account["role"] != role:\n            log', "if False:\n            log", ACCOUNT_TESTS),
    ("accounts.py", 'if account["status"] != "ACTIVE":\n            log', "if False:\n            log", ACCOUNT_TESTS),
    ("accounts.py", "s.expires_at > %s", "s.expires_at >= %s", ACCOUNT_TESTS),
    ("accounts.py", "s.last_seen > %s", "s.last_seen >= %s", ACCOUNT_TESTS),
    ("accounts.py", "AND a.status = 'ACTIVE'\"", '"', ACCOUNT_TESTS + ["backend/tests/app/test_pages.py"]),
    ("accounts.py", "by_email > config", "by_email >= config", ACCOUNT_TESTS),
    ("accounts.py", "by_address > config", "by_address >= config", ACCOUNT_TESTS),
    ("accounts.py", "or by_address > config.MAX_FAILURES_PER_ADDRESS", "", ACCOUNT_TESTS),
    ("accounts.py", 'db.run("DELETE FROM login_failures WHERE email = %s", (account["email"],))\n', "pass\n", ACCOUNT_TESTS),
    ("accounts.py", "(token_hash(token), account[", "(token[:64], account[", ACCOUNT_TESTS),
    ("accounts.py", 'raise UserError("The current password is wrong.")', "pass", ACCOUNT_TESTS),
    ("accounts.py", "end_sessions(db, account_id, except_token=token)", "pass", ACCOUNT_TESTS),
    ("accounts.py", '"DRIVER", "PENDING_APPROVAL")', '"DRIVER", "ACTIVE")', ACCOUNT_TESTS),
    ("accounts.py", '"STUDENT", "PENDING_APPROVAL")', '"STUDENT", "ACTIVE")', ACCOUNT_TESTS),
    ("checks.py", "re.fullmatch(config.STUDENT_EMAIL_PATTERN, email)", "re.search('cs[0-9]{3}@student', email)", ACCOUNT_TESTS),
    ("checks.py", "8 <= len(value) <= 128", "8 < len(value) <= 128", ACCOUNT_TESTS),
    ("checks.py", "if value <= now():", "if value < now():", ["backend/tests/qa/test_inputs.py"]),
    ("checks.py", "capacity = 1\n", "capacity = 2\n", ["backend/tests/qa/test_inputs.py", *ACCOUNT_TESTS]),
    ("checks.py", "smallest <= number <= largest", "smallest <= number", RIDE_TESTS),
    ("matching.py", 'if offer["seats_available"] < 1 or not', "if not", RIDE_TESTS),
    ("matching.py", 'if offer["seats_available"] < 1:\n        return []', "if False:\n        return []", RIDE_TESTS),
    ("matching.py", "or not times_fit(offer[\"departure_at\"], request[\"departure_at\"])", "", RIDE_TESTS),
    ("matching.py", "abs(first - second) <= timedelta", "abs(first - second) < timedelta", RIDE_TESTS),
    ("matching.py", "return found.detour_metres, found.pickup_metres", "return found.pickup_metres, found.detour_metres", RIDE_TESTS),
    ("matching.py", 'offer["radius_m"], offer["detour_m"])', 'offer["detour_m"], offer["radius_m"])', RIDE_TESTS),
    ("rides.py", 'if match is None:\n            raise UserError("This ride does not fit your request.")', "", RIDE_TESTS),
    ("rides.py", 'if offer["driver_id"] != driver_id:\n        raise AccessError("This booking', 'if False:\n        raise AccessError("This booking', RIDE_TESTS),
    ("rides.py", 'if offer["driver_id"] != driver_id:\n        raise AccessError("This ride', 'if False:\n        raise AccessError("This ride', RIDE_TESTS),
    ("rides.py", 'request is None or request["student_id"] != student_id', "request is None", RIDE_TESTS),
    ("rides.py", "if owner != account_id:", "if owner is None:", RIDE_TESTS),
    ("rides.py", "lifecycle.change_seats(db, offer, -1)", "pass", RIDE_TESTS),
    ("rides.py", 'lifecycle.set_request_status(db, request["id"], "BOOKED")', "pass", RIDE_TESTS),
    ("rides.py", 'if other["id"] != booking_id:', "if False:", RIDE_TESTS),
    ("rides.py", 'if request["status"] != "ACTIVE":\n                raise', "if False:\n                raise", RIDE_TESTS),
    ("rides.py", 'if offer["status"] == "FULL" or offer["seats_available"] < 1:', "if False:", RIDE_TESTS),
    ("rides.py", "if seats < taken:", "if seats < taken - 1:", RIDE_TESTS),
    ("rides.py", "if values != old and lifecycle", "if False and lifecycle", RIDE_TESTS),
    ("rides.py", 'if offer["departure_at"] > now():\n            raise UserError("You can complete', 'if False:\n            raise UserError("You can complete', RIDE_TESTS),
    ("rides.py", "AND status = 'REJECTED'\"", "AND status = 'NEVER'\"", RIDE_TESTS),
    ("rides.py", 'refuse_overlap(db, "ride_offers", "driver_id", driver_id, values[2], "(\'ACTIVE\', \'FULL\')")', "pass", RIDE_TESTS),
    ("rides.py", 'refuse_overlap(db, "ride_requests"', '(lambda *x: None)(db, "ride_requests"', RIDE_TESTS),
    ("lifecycle.py", '"SELECT * FROM ride_offers WHERE id = %s FOR UPDATE"', '"SELECT * FROM ride_offers WHERE id = %s"', RIDE_TESTS),
    ("lifecycle.py", "if status not in BOOKING_STEPS", "if False and status not in BOOKING_STEPS", RIDE_TESTS),
    ("lifecycle.py", "change_seats(db, offer, +1)", "pass", RIDE_TESTS),
    ("lifecycle.py", 'offer["status"] = "FULL" if seats == 0 else "ACTIVE"', 'offer["status"] = "ACTIVE"', RIDE_TESTS),
    ("lifecycle.py", 'set_request_status(db, booking["request_id"], "ACTIVE")', "pass", RIDE_TESTS),
    ("admin.py", "lifecycle.cancel_everything(db, account_id", "(lambda *x: None)(db, account_id", ADMIN_TESTS),
    ("admin.py", "end_sessions(db, account_id)\n            lifecycle", "lifecycle", ADMIN_TESTS),
    ("admin.py", 'if account["status"] not in allowed:', "if False:", ADMIN_TESTS),
    ("admin.py", 'if account is None or account["role"] == "ADMIN":', "if account is None:", ADMIN_TESTS),
    ("admin.py", '"""Run a SELECT for the Admin only."""\n    with transaction() as db:\n        require(db, admin_id, "ADMIN")', '"""x"""\n    with transaction() as db:\n        pass', ADMIN_TESTS),
    ("admin.py", "raise UserError(\"This account still has open rides.", "print(\"This account still has open rides.", ADMIN_TESTS),
    ("vehicles.py", 'raise UserError("Complete or cancel', 'print("Complete or cancel', RIDE_TESTS + ADMIN_TESTS),
]


def service_mistakes():
    for name, old, new, tests in CHOSEN:
        path = Path(S + name)
        text = (PROJECT_FOLDER / path).read_text(encoding="utf-8")
        if text.count(old) != 1:
            raise SystemExit(f"{name} has this text {text.count(old)} times, but needs it once: {old}")
        line = text[:text.index(old)].count("\n") + 1
        yield path, line, " ".join(f"{old}  ->  {new or '(removed)'}".split()), text.replace(old, new), tests


# ---- running ----

def copy_project(folder):
    skip = shutil.ignore_patterns(".git", ".venv", "docs", "__pycache__", ".env", "backups", ".nicegui", ".pytest_cache", ".hypothesis")
    shutil.copytree(PROJECT_FOLDER, folder, ignore=skip)
    return Path(folder)


def noticed(folder, tests, database, limit=SECONDS):
    """Run the tests until the first failure. Returns the name of the test that failed, or None."""
    environment = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "ROUTEMATES_TEST_DATABASE": database}
    try:
        answer = subprocess.run([sys.executable, "-m", "pytest", "-x", "-q", "--tb=no", "-p", "no:cacheprovider",
                                 "-k", "not random_sequences or 5", *tests],
                                cwd=folder, env=environment, capture_output=True, text=True, timeout=limit)
    except subprocess.TimeoutExpired:
        return "endless loop"
    if "Could not reach the MySQL server" in answer.stdout:
        time.sleep(130)         # Windows ran out of ports. This says nothing about the mistake, so try again
        return noticed(folder, tests, database, limit)
    if answer.returncode == 0:
        return None
    failed = [line.split(" ")[1] for line in answer.stdout.splitlines() if line.startswith(("FAILED", "ERROR"))]
    return failed[0].split("/")[-1] if failed else "the program does not start"


def main(name):
    mistakes = list({"dsa": dsa_mistakes, "services": service_mistakes}[name]())
    base = os.environ.get("ROUTEMATES_TEST_DATABASE", "routemates_test")
    # Each result is saved at once, so that a run can go on after the computer was switched off.
    progress, writing = Path(tempfile.gettempdir()) / f"routemates-mutation-{name}.csv", Lock()
    workers = 4 if name == "dsa" else 3
    with tempfile.TemporaryDirectory() as temporary:
        folders = Queue()
        for number in range(workers):
            folders.put((copy_project(Path(temporary) / f"copy{number}"), base + ("" if number == 0 else str(number + 1))))
        folder, database = folders.queue[0]
        tests = sorted({test for mistake in mistakes for test in mistake[4]})
        if (failed := noticed(folder, tests, database, 3600)) is not None:
            raise SystemExit(f"The tests must pass before the first mistake, but this one fails: {failed}")
        rows, saved = [], {}
        if progress.exists():
            with open(progress, newline="", encoding="utf-8") as file:
                saved = {row[0]: row[1:] for row in csv.reader(file) if len(row) == 3}

        def one(mistake):
            path, line, description, text, tests = mistake
            key = hashlib.sha256(text.encode()).hexdigest()
            if key in saved:
                rows.append((path.as_posix(), line, description, *saved[key]))
                return
            folder, database = folders.get()
            file = folder / path
            original = file.read_bytes()
            try:
                file.write_text(text, encoding="utf-8")
                result = noticed(folder, tests, database, SECONDS if name == "dsa" else 1800)
            finally:
                file.write_bytes(original)
                folders.put((folder, database))
            rows.append((path.as_posix(), line, description, "noticed" if result else "SURVIVED", result or ""))
            with writing, open(progress, "a", newline="", encoding="utf-8") as file:
                csv.writer(file).writerow([key, *rows[-1][3:]])
            print(f"{len(rows)}/{len(mistakes)}", *rows[-1], flush=True)
        with ThreadPoolExecutor(workers) as pool:
            list(pool.map(one, mistakes))
    path = PROJECT_FOLDER / "docs" / "testing" / "evidence" / f"mutation-{name}.csv"
    with open(path, "w", newline="", encoding="utf-8") as file:
        csv.writer(file, lineterminator="\n").writerows([("file", "line", "mistake", "result", "noticed by"), *sorted(rows)])
    progress.unlink(missing_ok=True)
    survived = sum(row[3] == "SURVIVED" for row in rows)
    print(f"{len(rows)} mistakes, {len(rows) - survived} noticed, {survived} survived. Saved {path}")


if __name__ == "__main__":
    main(sys.argv[1])
