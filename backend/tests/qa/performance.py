"""Measure times, queries and memory with much more data than one university department has.

Run: python -m backend.tests.qa.performance     (MYSQLDATABASE must be an own test database; its tables are emptied)
The result goes to docs/testing/evidence/performance.json. The six variants are measured by backend/benchmark.
"""
import ctypes
import json
import os
import random
import subprocess
import sys
import threading
import time
import tracemalloc
import urllib.request
from base64 import b64encode
from datetime import timedelta

import itsdangerous

from backend import config
from backend.clock import now
from backend.services import accounts, admin, map_service, matching, rides
from backend.storage import database
from backend.tests.qa.reconcile import broken_rules

SEED = 26122026
STUDENTS, DRIVERS, BOOKINGS = 1500, 500, 5000
SECRET = "only-for-the-tests-" + "x" * 32
PORT = 8096
TABLES = ["audit_logs", "notifications", "bookings", "ride_requests", "ride_offers", "vehicles", "login_failures", "sessions", "accounts"]


class Memory(ctypes.Structure):
    _fields_ = [("size", ctypes.c_uint32), ("faults", ctypes.c_uint32)] + [
        (name, ctypes.c_size_t) for name in ("peak", "now", "a", "b", "c", "d", "pages", "peak_pages")]


def megabytes(process=None):
    """Memory of this process (or of another one, by its handle) in MB. Windows only."""
    memory = Memory(size=ctypes.sizeof(Memory))
    kernel = ctypes.windll.kernel32
    kernel.GetCurrentProcess.restype = ctypes.c_void_p
    handle = ctypes.c_void_p(int(process) if process is not None else kernel.GetCurrentProcess())
    kernel.K32GetProcessMemoryInfo(handle, ctypes.byref(memory), memory.size)
    return round(memory.now / 1024 ** 2, 1)


def real_process(process):
    """The python.exe of a .venv only starts the real Python. Return a handle of that one."""
    command = f"(Get-CimInstance Win32_Process -Filter 'ParentProcessId={process.pid}' | Where-Object Name -eq 'python.exe').ProcessId"
    child = subprocess.run(["powershell", "-NoProfile", "-Command", command], capture_output=True, text=True).stdout.strip()
    ctypes.windll.kernel32.OpenProcess.restype = ctypes.c_void_p
    return ctypes.windll.kernel32.OpenProcess(0x1010, False, int(child)) if child else process._handle


def spread(values):
    values = sorted(values)
    return {"runs": len(values), "median_ms": round(values[len(values) // 2], 1), "p95_ms": round(values[int(len(values) * 0.95)], 1),
            "worst_ms": round(values[-1], 1)}


def fill(junctions):
    """2,001 accounts, open rides in the next days and 5,000 bookings of the past, all of them made up."""
    dice = random.Random(SEED)
    stamp = now()
    tomorrow = (stamp + timedelta(days=1)).replace(hour=8, minute=0, second=0)
    with database.transaction() as db:
        for table in TABLES:
            db.run(f"DELETE FROM {table}")
        first = accounts.insert_account(db, "admin@example.com", "Lahore-2026-test", "Admin", "ADMIN", "ACTIVE")
        some_hash = db.value("SELECT password_hash FROM accounts")

        def many(sql, rows):
            db.cursor.executemany(sql, rows)
        many("INSERT INTO accounts (id, email, password_hash, full_name, role, status, created_at, updated_at) VALUES (%s,%s,%s,%s,%s,'ACTIVE',%s,%s)",
             [(first + 1 + i, f"2099cs{i:04d}@student.uet.edu.pk", some_hash, f"Person {i}", "STUDENT" if i < STUDENTS else "DRIVER", stamp, stamp)
              for i in range(STUDENTS + DRIVERS)])
        students = [first + 1 + i for i in range(STUDENTS)]
        drivers = [first + 1 + STUDENTS + i for i in range(DRIVERS)]
        many("INSERT INTO vehicles (id, driver_id, category, make, model, color, registration_number, passenger_capacity, status, created_at) "
             "VALUES (%s,%s,'CAR','Make','Model','White',%s,4,'ACTIVE',%s)", [(d, d, f"LEA-{d}", stamp) for d in drivers])
        offer = ("INSERT INTO ride_offers (id, driver_id, vehicle_id, start_junction_id, start_label, departure_at, radius_m, detour_m, "
                 "seats_offered, seats_available, status, created_at, updated_at) VALUES (%s,%s,%s,%s,'Home',%s,%s,%s,%s,%s,%s,%s,%s)")
        request = ("INSERT INTO ride_requests (id, student_id, pickup_junction_id, pickup_label, departure_at, status, created_at, updated_at) "
                   "VALUES (%s,%s,%s,'Home',%s,%s,%s,%s)")
        base = db.value("SELECT COALESCE(MAX(id), 0) FROM ride_offers") + 1
        # one open offer for each driver and one open request for each student: 100 offers and 300 requests share one morning
        many(offer, [(base + i, d, d, dice.choice(junctions), tomorrow + timedelta(days=i % 5, minutes=dice.choice([0, 10, 20])),
                      dice.choice([2000, 4000, 8000]), dice.choice([1000, 2000, 4000]), 3, 3, "ACTIVE", stamp, stamp) for i, d in enumerate(drivers)])
        many(request, [(base + i, s, dice.choice(junctions), tomorrow + timedelta(days=i % 5, minutes=dice.choice([0, 10, 20])), "ACTIVE", stamp, stamp)
                       for i, s in enumerate(students)])
        # rides of the past: five passengers cannot share four seats, so every past offer has two
        old_offers, old_requests, old_bookings = [], [], []
        for i in range(BOOKINGS):
            offer_id, request_id = base + 10000 + i // 2, base + 10000 + i
            driver, student = drivers[(i // 2) % DRIVERS], students[i % STUDENTS]
            day = stamp - timedelta(days=1 + i // 40)
            if i % 2 == 0:
                old_offers.append((offer_id, driver, driver, junctions[0], day, 4000, 2000, 3, 1, "COMPLETED", day, day))
            old_requests.append((request_id, student, junctions[1], day, "COMPLETED", day, day))
            old_bookings.append((offer_id, request_id, student, 500, 9000, 800, "COMPLETED", day, day))
        many(offer, old_offers)
        many(request, old_requests)
        many("INSERT INTO bookings (offer_id, request_id, student_id, pickup_m, to_uet_m, detour_m, status, created_at, updated_at) "
             "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)", old_bookings)
        db.run("ANALYZE TABLE accounts")
    with database.transaction() as db:
        db.all("ANALYZE TABLE accounts, bookings, ride_offers, ride_requests")
    return first, students, drivers, base


class Counter:
    """Counts the statements and connections of our own database helper."""
    statements = connections = 0


def count_queries():
    execute, connect = database.Database.execute, database.connect

    def counted(self, sql, values):
        Counter.statements += 1
        return execute(self, sql, values)

    def connected():
        Counter.connections += 1
        return connect()
    database.Database.execute, database.connect = counted, connected


def measure(action, runs=20):
    action()                                        # warm up
    before = Counter.statements, Counter.connections
    times = []
    for _ in range(runs):
        start = time.perf_counter()
        action()
        times.append((time.perf_counter() - start) * 1000)
    return {**spread(times), "statements": (Counter.statements - before[0]) / runs, "connections": (Counter.connections - before[1]) / runs}


def services(first, students, drivers, base):
    results = {}
    for name, action in {
        "matches for an offer (300 requests that morning)": lambda: rides.matches_for_offer(drivers[0], base),
        "matches for a request (100 offers that morning)": lambda: rides.matches_for_request(students[0], base),
        "requests of a student": lambda: rides.requests_of(students[0]),
        "bookings of a student": lambda: rides.bookings_of_student(students[0]),
        "bookings of a driver": lambda: rides.bookings_of_driver(drivers[0]),
        "Admin: numbers of the dashboard": lambda: admin.dashboard(first),
        "Admin: list of 1,500 students": lambda: admin.list_accounts(first, "STUDENT"),
        "Admin: search in the bookings": lambda: admin.list_bookings(first, "", "Person 7"),
    }.items():
        results[name] = measure(action)
        print(name, results[name], flush=True)
    return results


def larger_matching(junctions):
    """5,000 students at once, more than the benchmark has. B to D have to agree."""
    dice = random.Random(SEED)
    departure = now() + timedelta(days=1)
    requests = [{"id": i, "email": f"2099cs{i:04d}@student.uet.edu.pk", "pickup_junction_id": dice.choice(junctions), "departure_at": departure} for i in range(5000)]
    result = {name: [] for name in ("B", "C0", "C1", "C2", "D")}
    found, wrong = [], 0
    for _ in range(10):
        offer = {"id": 1, "start_junction_id": dice.choice(junctions), "departure_at": departure, "seats_available": 3, "radius_m": 4000, "detour_m": 2000}
        answers = {}
        for name, times in result.items():
            matches, _, milliseconds = matching.run_variant(name, offer, requests)
            times.append(milliseconds)
            answers[name] = [(m.student.row["id"], m.pickup_metres, m.detour_metres) for m in matches]
        found.append(len(answers["D"]))
        wrong += any(answer != answers["D"] for answer in answers.values())
    return {"students": 5000, "drivers": 10, "matches": found, "calls_with_different_answers": wrong,
            "variants": {name: spread(times) for name, times in result.items()}}


def growth(drivers, base):
    """Does the memory keep growing? 3,000 searches in five equal parts."""
    parts = [megabytes()]
    for _ in range(5):
        for i in range(600):
            rides.matches_for_offer(drivers[i % DRIVERS], base + i % DRIVERS)
        parts.append(megabytes())
    return parts


def pages(first, students, drivers, base):
    """Whole pages of the real application, one after the other and then 20 at the same moment."""
    signer = itsdangerous.TimestampSigner(SECRET)

    def cookie(role, account):
        token = accounts.open_session(role, account)
        return signer.sign(b64encode(json.dumps({"id": f"{role}-{account}", "token": token}).encode())).decode()

    def get(path, value):
        start = time.perf_counter()
        request = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", headers={"Cookie": f"session={value}"})
        with urllib.request.urlopen(request, timeout=60) as answer:
            body = answer.read()
            assert answer.status == 200 and answer.geturl().endswith(path), (path, answer.geturl())
        return (time.perf_counter() - start) * 1000, len(body)
    environment = {**os.environ, "PORT": str(PORT), "APP_HOST": "127.0.0.1", "STORAGE_SECRET": SECRET}
    started = time.perf_counter()
    server = subprocess.Popen([sys.executable, "main.py"], cwd=config.PROJECT_FOLDER, env=environment, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        while True:
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=2).read()
                break
            except OSError:
                assert time.perf_counter() - started < 90, "the application did not start"
                time.sleep(0.1)
        result = {"start of the application, seconds": round(time.perf_counter() - started, 1)}
        handle = real_process(server)
        student, driver, boss = cookie("STUDENT", students[0]), cookie("DRIVER", drivers[0]), cookie("ADMIN", first)
        for path, value in [("/", ""), ("/student", student), ("/student/notifications", student), (f"/student/requests/{base}", student),
                            ("/driver", driver), (f"/driver/offers/{base}", driver), ("/admin", boss), ("/admin/students", boss),
                            ("/admin/bookings", boss), ("/admin/map", boss)]:
            get(path, value)
            answers = [get(path, value) for _ in range(10)]
            result[path.replace(str(base), "ID")] = {**spread([a[0] for a in answers]), "kilobytes": round(answers[0][1] / 1024)}
        visitors = [cookie("STUDENT", student) for student in students[10:30]]
        times = []
        threads = [threading.Thread(target=lambda v=value: times.append(get("/student", v)[0])) for value in visitors]
        start = time.perf_counter()
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        result["20 students open their dashboard at the same moment"] = {**spread(times), "all_answered": len(times) == 20,
                                                                          "together_ms": round((time.perf_counter() - start) * 1000)}
        result["memory of the server, MB"] = megabytes(handle)
        for _ in range(300):
            get("/student", student)
        result["memory after 300 more pages, MB"] = megabytes(handle)
        time.sleep(75)                              # NiceGUI forgets pages that nobody has open
        get("/student", student)
        result["memory 75 seconds later, MB"] = megabytes(handle)
        return result
    finally:
        server.kill()
        server.wait()


def main():
    if "test" not in config.MYSQL_DATABASE:
        raise SystemExit("Give an own test database in MYSQLDATABASE. Its tables are emptied.")
    database.migrate()
    tracemalloc.start()
    start = time.perf_counter()
    service = map_service.get()
    loading = {"seconds_with_memory_measurement": round(time.perf_counter() - start, 2), "python_objects_mb": round(tracemalloc.get_traced_memory()[0] / 1024 ** 2, 1)}
    tracemalloc.stop()
    start = time.perf_counter()
    map_service.load()
    loading["seconds"] = round(time.perf_counter() - start, 2)
    loads = []
    service_load, map_service.load = map_service.load, lambda: loads.append(1)
    road_map = service.road_map
    junctions = [road_map.junction_ids[v] for v in range(len(road_map.junction_ids)) if road_map.can_reach_uet[v] and v != road_map.uet]
    first, students, drivers, base = fill(junctions)
    path = config.PROJECT_FOLDER / "docs" / "testing" / "evidence" / "performance.json"
    if sys.argv[1:] == ["pages"]:                   # measure only the pages again
        report = json.loads(path.read_text(encoding="utf-8")) | {"pages": pages(first, students, drivers, base)}
        path.write_text(json.dumps(report, indent=1), encoding="utf-8")
        print(json.dumps(report["pages"], indent=1))
        return
    count_queries()
    report = {"seed": SEED, "accounts": 1 + STUDENTS + DRIVERS, "past_bookings": BOOKINGS, "open_requests": STUDENTS, "open_offers": DRIVERS,
              "road map": loading, "services": services(first, students, drivers, base), "larger matching": larger_matching(junctions),
              "memory after 0, 600 ... 3000 searches, MB": growth(drivers, base)}
    report["times the road map was loaded again"] = len(loads)
    map_service.load = service_load
    report["pages"] = pages(first, students, drivers, base)
    report["broken database rules"] = len(broken_rules())
    path.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
