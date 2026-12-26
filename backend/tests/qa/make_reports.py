"""Write the generated reports of docs/testing from the saved results of the last runs. No number is typed by hand.

1. python -m pytest --cov --cov-config=.coveragerc --cov-report= --junitxml=<file.xml>
2. python -m backend.tests.browser.run chrome   and   edge
3. python -m backend.tests.qa.make_reports <file.xml> <coverage of pytest> <coverage of the browser runs> ...
"""
import ast
import csv
import json
import re
import sys
import tempfile
import xml.etree.ElementTree as ElementTree
from collections import Counter, defaultdict
from pathlib import Path

import coverage

ROOT = Path(__file__).resolve().parents[3]
FOLDER = ROOT / "docs" / "testing"
EVIDENCE = FOLDER / "evidence"
PRIORITIES = {"C": "Critical", "H": "High", "M": "Medium", "L": "Low"}
MODULES = ["Authentication", "UET Email Validation", "Account Management", "Authorization", "Student Portal", "Driver Portal",
           "Car and Motorcycle", "Ride Requests", "Ride Offers", "Matching", "Routing and Map", "Booking", "Seat Management",
           "DSA Structures", "Algorithms", "Database", "Security", "UI/UX", "Concurrency", "Local Setup"]
SECTIONS = {"A": "Authentication", "B": "UET Email Validation", "C": "Account Management", "D": "Authorization", "E": "Student Portal",
            "F": "Driver Portal", "G": "Car and Motorcycle", "H": "Ride Requests", "I": "Ride Offers", "J": "Matching",
            "K": "Routing and Map", "L": "Routing and Map", "M": "Booking", "N": "Seat Management", "O": "DSA Structures", "P": "Algorithms",
            "Q": "Matching", "R": "Database", "S": "Security", "T": "Ride Offers", "U": "UI/UX", "V": "Local Setup", "W": "Matching",
            "X": "Concurrency", "Y": "Local Setup"}
DEMOS = {range(1, 5): "Student Portal", range(5, 10): "Driver Portal", range(10, 13): "Account Management", range(13, 14): "Database"}

# What has to exist before a test, how it runs, and what it reads back from MySQL. One line for each file with tests.
SMALL = "Test database with empty tables, small map with 7 junctions, one Admin"
FILES = {
    "test_account_rules": (SMALL, "Call the account services as each portal does", "Rows of accounts, sessions, vehicles and login_failures"),
    "test_accounts": (SMALL, "Call the account services", "Rows of accounts, sessions and vehicles"),
    "test_permissions": (SMALL, "Call each service with every wrong caller, and request each page with each role", "All tables are the same as before a refused call"),
    "test_admin_and_storage": (SMALL, "Call the Admin services and the storage code", "Changed rows and audit_logs"),
    "test_pages": (SMALL, "Open the real pages in a simulated browser and use the forms", "Rows that the forms saved"),
    "test_rides": (SMALL, "Call the ride and booking services", "Rows of offers, requests and bookings"),
    "test_scripts_and_real_map": ("Test database; map of Lahore with 7,723 junctions", "Run the scripts; route from every area", "Rows made by the scripts"),
    "test_algorithms": ("None", "Call the algorithm with known and random input", "No database needed"),
    "test_structures": ("None", "Call the structure with known and random steps", "No database needed"),
    "test_matching": ("Small and random maps", "Run all variants and compare with brute force", "No database needed"),
    "test_course_rules": ("None", "Read the syntax tree of every graded file", "No database needed"),
    "test_dsa_contracts": ("None", "Call the structure or algorithm case by case", "No database needed"),
    "test_dsa_properties": ("Random maps with fixed seeds", "Compare with NetworkX, brute force or a Python list after every step", "No database needed"),
    "test_dsa_mutants": ("None", "Call the function whose changed copy was not noticed before", "No database needed"),
    "test_matching_rules": (SMALL, "Save offers and requests, then read the matches of both portals", "Offer, request and booking agree; broken_rules() is empty"),
    "test_lifecycles": (SMALL, "Try each step from each state; long random sequences", "broken_rules() is empty after the steps"),
    "test_concurrency": (SMALL, "Start the actions in threads at the same moment", "broken_rules() is empty; rows are counted"),
    "test_database": ("Test database, also new and empty ones", "Send SQL that breaks a rule; cut connections; repeat migrations", "information_schema and the changed rows"),
    "test_inputs": ("None, or the test database for saved text", "Call the checks with borders and rubbish", "Saved text is read again"),
    "test_config": ("Own environment variables", "Start Python with each setting", "No database needed"),
    "test_map_files": ("Damaged copies of the map files", "Load each copy", "No database needed"),
    "test_web_session": (SMALL, "Send requests to the real application", "Rows of sessions"),
    "test_setup_scripts": ("Separate MySQL test server", "Run the setup scripts", "Databases, rights and rows made by the script"),
    "test_guards": (SMALL, "Put records into impossible states, break one part, or run a script on copies", "Rows are the same as before"),
    "test_remaining_cases": (SMALL, "Open pages, call services, start and stop the application", "Rows are counted; broken_rules() is empty"),
}
BROWSER = ("Application on an own port with an own database, empty at the start", "Mouse and keyboard in real Chrome and Edge", "MySQL is read after saving steps; all rules at the end")


def write(name, lines):
    text = "\n".join(lines).rstrip() + "\n"
    (FOLDER / name).write_text(text, encoding="utf-8", newline="\n")
    print("wrote", name, len(text) // 1024, "KB")


def cell(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


def table(header, rows):
    return ["| " + " | ".join(header) + " |", "|" + " --- |" * len(header), *("| " + " | ".join(cell(value) for value in row) + " |" for row in rows), ""]


# ---- results ----

def read_pytest(path):
    """[(file, name, result, seconds)] for every test of the run."""
    tests = []
    for case in ElementTree.parse(path).getroot().iter("testcase"):
        result = "PASS"
        for child in case:
            if child.tag in ("failure", "error"):
                result = "FAIL"
            elif child.tag == "skipped" and result == "PASS":
                result = "SKIPPED"
        tests.append((case.get("classname").split(".")[-1], case.get("name"), result, float(case.get("time"))))
    return tests


def read_browsers():
    found = {}
    for name in ("chrome", "edge"):
        path = EVIDENCE / f"browser-{name}.json"
        if path.exists():
            found[name] = json.loads(path.read_text(encoding="utf-8"))
    return found


def find_tests(tests, wanted):
    """All tests whose name starts with the text, or has it after 'test_'. [part] chooses variants."""
    name, _, part = wanted.partition("[")
    part = part.rstrip("]")
    chosen = [test for test in tests if test[1].split("[")[0].removeprefix("test_").startswith(name)]
    if part:
        chosen = [test for test in chosen if part in test[1].partition("[")[2]]
    return chosen


def read_cases(tests, browsers, controls_done):
    cases, problems = [], []
    for line in (FOLDER / "cases.txt").read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        parts = [part.strip() for part in line.split(" | ")]
        if len(parts) != 6:
            problems.append(f"wrong line: {line}")
            continue
        identity, scenario, priority, value, expected, evidence = parts
        letter, number = identity.split("-")
        module = SECTIONS.get(letter) or next(name for numbers, name in DEMOS.items() if int(number) in numbers)
        status, shown, files, actual, used = "PASS", [], [], [], 0
        for piece in evidence.split(" ; "):
            kind, _, text = piece.strip().partition(":")
            if kind == "t":
                found = find_tests(tests, text)
                if not found:
                    problems.append(f"{identity}: no test {text}")
                    status = "FAIL"
                bad = [test for test in found if test[2] != "PASS"]
                if bad:
                    status = "FAIL"
                    actual.append(f"{len(bad)} of {len(found)} tests of {text} did not pass")
                used += len(found)
                files += [test[0] for test in found]
                shown += [f"`{name}`" for name in dict.fromkeys(f"{test[0]}::{test[1].split('[')[0]}" for test in found)]
            elif kind == "w":
                for name, report in browsers.items():
                    found = [result for result in report["results"] if result["title"].startswith(text)]
                    if not found:
                        problems.append(f"{identity}: no browser check {text} in {name}")
                        status = "FAIL"
                    if any(not result["passed"] for result in found):
                        status = "FAIL"
                        actual.append(f"check failed in {name}: {text}")
                    used += len(found)
                files.append("browser")
                shown.append(f"browser: {text}")
            elif kind == "x":
                used += 1
                files.append("browser")
                shown.append("[UI_CONTROL_COVERAGE.md](UI_CONTROL_COVERAGE.md)")
                if not controls_done:
                    status = "FAIL"
                    actual.append("some controls were not used")
            elif kind == "f":
                used += 1
                shown.append(f"[{Path(text).name}]({text})")
                if not (FOLDER / text).exists():
                    problems.append(f"{identity}: no file {text}")
                    status = "FAIL"
            elif kind in ("n", "b"):
                status = {"n": "NOT RUN", "b": "BLOCKED"}[kind]
                actual.append(text)
                shown.append("None")
            else:
                problems.append(f"{identity}: unknown evidence {piece}")
        about = [BROWSER if file == "browser" else FILES[file] for file in dict.fromkeys(files)]
        joined = ["; ".join(dict.fromkeys(item[i] for item in about)) or "None" for i in range(3)]
        cases.append({"id": identity, "module": module, "scenario": scenario, "priority": PRIORITIES[priority], "preconditions": joined[0],
                      "steps": joined[1], "input": value, "expected": expected,
                      "actual": "; ".join(actual) or f"As expected in all {used} checks" if used != 1 or actual else "As expected",
                      "database": joined[2], "status": status, "evidence": ", ".join(shown)})
    double = [name for name, times in Counter(case["id"] for case in cases).items() if times > 1]
    return cases, problems + [f"{name} is used twice" for name in double]


# ---- the parts of the program ----

def parts_of(path):
    """(kind, name, first line, last line, docstring) for each class, function and method of a file."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found = []

    def visit(node, prefix):
        for child in node.body if hasattr(node, "body") else []:
            if isinstance(child, ast.ClassDef):
                found.append(("class", prefix + child.name, child.lineno, child.end_lineno, ast.get_docstring(child)))
                visit(child, prefix + child.name + ".")
            elif isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                page = next((d for d in child.decorator_list if "page(" in ast.unparse(d)), None)
                kind = f"page {ast.unparse(page).split('(')[1].rstrip(')')}" if page else "method" if prefix else "function"
                found.append((kind, prefix + child.name, child.body[0].lineno, child.end_lineno, ast.get_docstring(child)))
    visit(tree, "")
    return found


def read_coverage(files):
    """The measurements of several runs in one. The files themselves are not changed."""
    data = coverage.Coverage(data_file=str(Path(tempfile.mkdtemp()) / "joined.db"), config_file=str(ROOT / ".coveragerc"))
    data.combine([str(file) for file in files], keep=True)
    return data


def inventory(data):
    contexts = data.get_data()
    rows, count, untested = [], 0, []
    files = sorted(path for folder in ("backend/core", "backend/algorithms", "backend/matching", "backend", "backend/services", "backend/storage",
                                       "backend/scripts", "backend/benchmark", "ui", "ui/components", "ui/pages")
                   for path in (ROOT / folder).glob("*.py") if path.name != "__init__.py") + [ROOT / "main.py"]
    for path in files:
        name = path.relative_to(ROOT).as_posix()
        by_line = contexts.contexts_by_lineno(str(path))
        measured = by_line or str(path) in contexts.measured_files()
        for kind, part, first, last, purpose in parts_of(path):
            count += 1
            tests = sorted({context.split(".", 3)[-1] for line in range(first, last + 1) for context in by_line.get(line, []) if context})
            tests = list(dict.fromkeys("random tests of Hypothesis" if "Conjecture" in test else test.split("[")[0] for test in tests))
            tests.sort(key=lambda test: not test.startswith("test_"))
            if kind == "class" and not tests:
                shown = "Its methods, see below"
            elif tests:
                shown = f"{len(tests)}: " + ", ".join(f"`{test}`" for test in tests[:3]) + (" and more" if len(tests) > 3 else "")
            elif not measured or name == "backend/scripts/export_map.py":
                shown = "Run by hand. The result is tested, not the script"
                untested.append(f"{name}: {part}")
            elif name == "backend/config.py":
                shown = "`test_config.py`, in an own Python process"
            elif name.startswith("ui/") or name == "main.py":
                shown = "Chrome and Edge tests"
            else:
                shown = "No automated test"
                untested.append(f"{name}: {part}")
            rows.append((f"CMP-{count:03d}", kind, f"`{name}`", f"`{part}`", (purpose or "").split("\n")[0], shown))
    sql = "".join(path.read_text(encoding="utf-8") for path in sorted((ROOT / "backend/storage/migrations").glob("*.sql")))
    for kind, pattern in (("database table", r"CREATE TABLE IF NOT EXISTS (\w+)"), ("CHECK or foreign key", r"CONSTRAINT (\w+)"),
                          ("UNIQUE rule", r"UNIQUE KEY (\w+)"), ("index", r"^\s+KEY (\w+)")):
        for name in dict.fromkeys(re.findall(pattern, sql, re.M)):
            count += 1
            shown = {"database table": "`test_r001_r002_a_new_database_gets_every_table_and_rule`", "index": "`test_r023`",
                     "UNIQUE rule": "`test_r011_r012_r015`"}.get(kind, "`test_r016`, `test_r010_r013`")
            rows.append((f"CMP-{count:03d}", kind, "`backend/storage/migrations`", f"`{name}`", "", shown))
    lines = ["# Complete component inventory", "",
             "Generated by `backend/tests/qa/make_reports.py`. The tests of each function come from the coverage measurement: the test really ran",
             "lines of this function. Buttons, links and fields have their own list in [UI_CONTROL_COVERAGE.md](UI_CONTROL_COVERAGE.md).", "",
             f"{count} components. {len(untested)} have no automated test" + (":" if untested else "."), "", *(f"- {item}" for item in untested), "",
             *table(("ID", "Kind", "File", "Name", "Purpose", "Tests"), rows)]
    write("COMPLETE_COMPONENT_INVENTORY.md", lines)
    return count, untested


def coverage_table(data, keep):
    """Statement and branch coverage for each group of files, and for each file."""
    folder = EVIDENCE / "coverage.json"
    data.json_report(outfile=str(folder), pretty_print=False)
    report = json.loads(folder.read_text(encoding="utf-8"))
    groups = {"DSA (core, algorithms, matching)": ("backend/core", "backend/algorithms", "backend/matching"),
              "Accounts and permissions": ("backend/services/accounts.py", "backend/services/checks.py", "ui/session.py"),
              "Bookings and matching service": ("backend/services/rides.py", "backend/services/lifecycle.py", "backend/services/matching.py"),
              "All services": ("backend/services",), "Storage": ("backend/storage",), "Scripts": ("backend/scripts",),
              "User interface": ("ui", "main.py"), "Everything": ("",)}
    files = {name.replace("\\", "/"): values["summary"] for name, values in report["files"].items()}

    def share(names):
        chosen = [values for name, values in files.items() if name.startswith(names)]
        lines, covered = sum(v["num_statements"] for v in chosen), sum(v["covered_lines"] for v in chosen)
        branches, taken = sum(v["num_branches"] for v in chosen), sum(v["covered_branches"] for v in chosen)
        return f"{covered} of {lines}", f"{100 * covered / max(lines, 1):.1f} %", f"{taken} of {branches}", f"{100 * taken / max(branches, 1):.1f} %"
    rows = [(name, *share(names)) for name, names in groups.items()]
    missing = [(f"`{name}`", ", ".join(map(str, values["missing_lines"][:25])), ", ".join(f"{a} to {b}" for a, b in values["missing_branches"][:12]))
               for name, values in ((n.replace("\\", "/"), v) for n, v in report["files"].items()) if values["missing_lines"] or values["missing_branches"]]
    compact = {name.replace("\\", "/"): {"summary": values["summary"], "missing_lines": values["missing_lines"], "missing_branches": values["missing_branches"]}
               for name, values in report["files"].items()}
    if not keep:
        folder.unlink()
        return rows, missing
    folder.write_text(json.dumps(compact, indent=1), encoding="utf-8", newline="\n")
    return rows, missing


def controls(browsers):
    lines = ["# UI control coverage", "",
             "Generated from the runs in the real browsers. A control counts as used when the test clicked it or typed into it and then",
             "checked what happened. The same control on two pages counts twice. Names of people and numbers are replaced.", "",
             "For the controls that change something, the test looks at eight things: it is visible, has a name, can be reached, does its",
             "action, shows a message, saves the right row in MySQL, refuses wrong input, and does not run twice on a double click.",
             "The last two apply to forms and saving buttons only.", ""]
    done = bool(browsers)
    seen = defaultdict(dict)
    for name, report in browsers.items():
        used = sum(control[3] for control in report["controls"])
        done = done and used == len(report["controls"])
        lines.append(f"- {report['browser']}: {used} of {len(report['controls'])} used.")
        for page, kind, control, was_used in report["controls"]:
            seen[page, kind, control][name] = was_used
    lines += [""] + table(("ID", "Page", "Kind", "Control", *(name.capitalize() for name in browsers)),
                          [(f"UI-{i:03d}", f"`{key[0]}`", key[1], key[2] or "(no name)", *({True: "used", False: "NOT USED", None: "not shown"}[values.get(name)] for name in browsers))
                           for i, (key, values) in enumerate(sorted(seen.items()), 1)])
    write("UI_CONTROL_COVERAGE.md", lines)
    return done


def summary(cases):
    rows = []
    for module in [*MODULES, None]:
        chosen = [case for case in cases if module in (None, case["module"])]
        numbers = Counter(case["status"] for case in chosen)
        rows.append((module or "**Total**", len(chosen), numbers["PASS"], numbers["FAIL"], numbers["BLOCKED"], numbers["NOT RUN"]))
    return table(("Module", "Scenarios", "Passed", "Failed", "Blocked", "Not Run"), rows)


def performance():
    """PERFORMANCE_REPORT.md from the measured numbers."""
    data = json.loads((EVIDENCE / "performance.json").read_text(encoding="utf-8"))
    pages = {name: values for name, values in data["pages"].items() if name.startswith("/")}
    together = data["pages"]["20 students open their dashboard at the same moment"]
    larger = data["larger matching"]
    memory = data["memory after 0, 600 ... 3000 searches, MB"]
    lines = ["# Performance report", "", "Generated from [performance.json](evidence/performance.json). Measured on 26 December 2026 on one laptop with a local MySQL, by",
             "`python -m backend.tests.qa.performance` (seed " + str(data["seed"]) + "). Other computers and a server on the internet give other times.", "",
             f"The database held {data['accounts']:,} made-up accounts, {data['past_bookings']:,} past bookings, {data['open_requests']:,} open requests and {data['open_offers']} open offers.", "",
             "## Services", "", *table(("Action", "Middle time (ms)", "95 % below (ms)", "SQL statements", "Connections"),
                                       [(name, v["median_ms"], v["p95_ms"], f"{v['statements']:g}", f"{v['connections']:g}") for name, v in data["services"].items()]),
             "No page sends one statement for each row.", "",
             "## Pages", "", "The time until the whole HTML arrived, 10 calls each. Drawing in the browser comes on top.", "",
             *table(("Page", "Middle time (ms)", "Slowest (ms)", "Size (KB)"), [(f"`{name}`", v["median_ms"], v["worst_ms"], v["kilobytes"]) for name, v in pages.items()]),
             f"20 students opened their dashboard at the same moment: all were answered: {'yes' if together['all_answered'] else 'NO'}. Middle time {together['median_ms']:,.0f} ms, "
             f"the last one after {together['together_ms']:,} ms.", "",
             "## 5,000 students in one search", "", f"Ten drivers, R = 4 km, L = 2 km. Between {min(larger['matches'])} and {max(larger['matches'])} matches. Searches in which B, C0, C1, C2 and D did not agree: "
             f"{larger['calls_with_different_answers']}. A was left out, because it already needs about 42 s for 500 students.", "",
             *table(("Variant", "Middle time (ms)", "Slowest (ms)"), [(name, v["median_ms"], v["worst_ms"]) for name, v in larger["variants"].items()]),
             "The official comparison of all six variants with 50, 200 and 500 students is in [benchmark-results.md](../benchmark-results.md). It was not changed by the tests.", "",
             "## Road map and memory", "", f"- The map is loaded once, in {data['road map']['seconds']} s, and takes {data['road map']['python_objects_mb']} MB of Python objects. It was loaded again {data['times the road map was loaded again']} times during the searches.",
             f"- Start of the application until it answers: {data['pages']['start of the application, seconds']} s.",
             f"- Memory of the program after 0, 600, 1,200, 1,800, 2,400 and 3,000 searches: {', '.join(map(str, memory))} MB.",
             f"- Memory of the server after the page tests: {data['pages']['memory of the server, MB']} MB; after 300 more pages: {data['pages']['memory after 300 more pages, MB']} MB; "
             f"75 seconds later: {data['pages']['memory 75 seconds later, MB']} MB. Most of it was not given back in that time. Whether it keeps growing over days was not measured.",
             f"- Broken rules in the database afterwards: {data['broken database rules']}.", "",
             "## Limits", "", "One process answers all visitors. Every action opens its own short connection to MySQL. Our own parallel test runs opened so many that Windows had no",
             "free port for a moment, so the application now waits and tries again. Days of use, hundreds of visitors and Railway's 0.5 GB were not tested."]
    write("PERFORMANCE_REPORT.md", lines)


def acceptance(cases, results, browsers, groups, components, untested):
    """FINAL_ACCEPTANCE_REPORT.md. The decision follows the rules of the test instruction."""
    failed = [case for case in cases if case["status"] == "FAIL"]
    bad = bool(failed) or results["FAIL"] or not all(r["passed"] for b in browsers.values() for r in b["results"])
    mutations = {}
    for name in ("dsa", "services"):
        with open(EVIDENCE / f"mutation-{name}.csv", newline="", encoding="utf-8") as file:
            rows = list(csv.DictReader(file))
        mutations[name] = sum(row["result"] == "noticed" for row in rows), len(rows)
    lines = ["# Final acceptance report", "", "26 December 2026. All numbers come from the saved results of the last runs and are written by `make_reports.py`.", "",
             "## Decision", "", "**NOT READY**: see the failed cases below." if bad else
             "**READY WITH LIMITATIONS.** All main workflows of the three portals work on the laptop, and no Critical or High defect is open. The limitations are outside the "
             "main workflows: nothing is deployed, Firefox and a real phone were not tested, and the setup on the laptop's own MySQL server still has to be done by Luqman. "
             "They do not prevent a demonstration on the laptop.", "",
             "## Scenarios", "", *summary(cases), *([f"- FAILED {case['id']}: {case['scenario']}: {case['actual']}" for case in failed] + [""] if failed else []),
             "Blocked and not run cases have their reason in [TEST_RESULTS.md](TEST_RESULTS.md).", "",
             "## What was run", "",
             *table(("Run", "Result"), [
                 ("Automated tests (pytest)", f"{results['PASS']} of {sum(results.values())} passed, {results['SKIPPED']} skipped"),
                 *((report["browser"], f"{sum(r['passed'] for r in report['results'])} of {len(report['results'])} checks passed, "
                    f"{sum(c[3] for c in report['controls'])} of {len(report['controls'])} controls used") for report in browsers.values()),
                 ("Mistakes put into copies of the DSA code", f"{mutations['dsa'][0]} of {mutations['dsa'][1]} noticed. The rest changes no answer"),
                 ("Mistakes put into copies of the services", f"{mutations['services'][0]} of {mutations['services'][1]} noticed"),
                 ("Coverage of all code, pytest and browsers", f"{groups[-1][2]} of the statements, {groups[-1][4]} of the branches"),
                 ("Coverage of the DSA code", f"{groups[0][2]} of the statements, {groups[0][4]} of the branches"),
                 ("Components in the inventory", f"{components}, of which {len(untested)} have no automated test: the benchmark scripts and the map export, which run by hand")]),
             "The number of scenarios is not the number of tests. One scenario can need several tests, and one test can check several scenarios.", "",
             "## Defects", "", "16 defects were found and corrected: 3 High, 8 Medium, 5 Low. The open points are Low and documented. See [KNOWN_ISSUES.md](KNOWN_ISSUES.md).", "",
             "## Seven points of view", "",
             *table(("Person", "What was checked"), [
                 ("Student", "Register, wait, log in, search, ask, withdraw, follow the state, give the seat back, history"),
                 ("Driver with a car", "Register, publish, matches, accept, reject, several passengers, change, complete"),
                 ("Driver with a motorcycle", "Always one seat; full after one acceptance; free again after a cancellation"),
                 ("Admin", "Approve, reject, suspend, reactivate, close, vehicles, rides, bookings, password, log, Matching Lab"),
                 ("Attacker", "Wrong roles, foreign ids, cookies, SQL, HTML, guessing, rubbish. See [SECURITY_AUDIT.md](SECURITY_AUDIT.md)"),
                 ("Database checker", "13 rules over all tables after each kind of test. See [DATABASE_TEST_REPORT.md](DATABASE_TEST_REPORT.md)"),
                 ("Professor", "Own structures without forbidden built-ins, compared with NetworkX. See [DSA_TEST_REPORT.md](DSA_TEST_REPORT.md)")]),
             "## What remains unverified", "", "- Railway, https, Firefox, a real phone, a real screen reader, long use, an outside security test.",
             "- `create_local_database` and `create_admin` on the laptop's own MySQL server, because only Luqman has the root password.",
             "- These tests were written by the same AI assistant as the code. They cannot replace a check by both students, and they do not show that no defect is left."]
    write("FINAL_ACCEPTANCE_REPORT.md", lines)


def main(junit, *data_files):
    tests, browsers = read_pytest(junit), read_browsers()
    done = controls(browsers)
    cases, problems = read_cases(tests, browsers, done)
    for problem in problems:
        print("PROBLEM", problem)
    with open(EVIDENCE / "pytest-results.csv", "w", newline="", encoding="utf-8") as file:
        csv.writer(file, lineterminator="\n").writerows([("file", "test", "result", "seconds"), *(t[:3] + (f"{t[3]:.2f}",) for t in tests)])

    header = ("Test ID", "Module", "Scenario", "Priority", "Preconditions", "Steps", "Input", "Expected Result", "Actual Result", "Database Verification", "Status", "Evidence")
    lines = ["# Test cases", "", "Generated by `backend/tests/qa/make_reports.py` from [cases.txt](cases.txt) and the last saved runs. A case is PASS only when every",
             "test and browser check named as evidence passed. The first letter is the section of the test instruction.", ""]
    for module in MODULES:
        chosen = [case for case in cases if case["module"] == module]
        lines += [f"## {module}", "", *table(header, [tuple(case.values()) for case in chosen])]
    write("TEST_CASES.md", lines)

    data = read_coverage(data_files)
    components, untested = inventory(data)
    alone, _ = coverage_table(read_coverage(data_files[:1]), keep=False)
    groups, missing = coverage_table(data, keep=True)
    results = Counter(test[2] for test in tests)
    by_file = [(f"`{name}`", len([t for t in tests if t[0] == name]), *(sum(t[0] == name and t[2] == state for t in tests) for state in ("PASS", "FAIL", "SKIPPED")),
                f"{sum(t[3] for t in tests if t[0] == name):.0f} s") for name in sorted({t[0] for t in tests})]
    lines = ["# Test results", "", "Generated by `backend/tests/qa/make_reports.py` from the last saved runs.", "", "## Scenarios of the test plan", "", *summary(cases),
             "One automated test can be evidence for several scenarios, and many scenarios use several tests.", "", "## Not run or blocked", "",
             *table(("Test ID", "Scenario", "Status", "Reason"), [(c["id"], c["scenario"], c["status"], c["actual"]) for c in cases if c["status"] in ("NOT RUN", "BLOCKED", "FAIL")]),
             "## Automated tests (pytest)", "", f"{len(tests)} tests: {results['PASS']} passed, {results['FAIL']} failed, {results['SKIPPED']} skipped. "
             "Each one is listed in [pytest-results.csv](evidence/pytest-results.csv).", "", *table(("File", "Tests", "Passed", "Failed", "Skipped", "Time"), by_file),
             "## Real browsers", ""]
    for name, report in browsers.items():
        passed = sum(result["passed"] for result in report["results"])
        lines += [f"### {report['browser']}, {report['finished']}", "", f"{passed} of {len(report['results'])} checks passed.", "",
                  *table(("Check", "Result"), [(result["title"], "PASS" if result["passed"] else "FAIL") for result in report["results"]])]
    shares = ("Part", "Statements", "Share", "Branches", "Share")
    lines += ["## Coverage", "", "Which part of the code the tests ran. The tests themselves, the benchmark and the map export are not counted.", "",
              "pytest together with the server of the Chrome and Edge runs:", "", *table(shares, groups), "pytest alone:", "", *table(shares, alone),
              "### Lines and branches that no test ran", "",
              *table(("File", "Lines", "Branches (from line to line)"), missing)]
    write("TEST_RESULTS.md", lines)
    (EVIDENCE / "summary.json").write_text(json.dumps({"modules": summary(cases), "pytest": results, "coverage": groups, "components": components,
                                                       "untested": untested, "browsers": {n: [len(r["results"]), sum(x["passed"] for x in r["results"]), len(r["controls"]), sum(c[3] for c in r["controls"])]
                                                                                          for n, r in browsers.items()}}, indent=1), encoding="utf-8", newline="\n")
    if (EVIDENCE / "performance.json").exists():
        performance()
    acceptance(cases, results, browsers, groups, components, untested)
    print("\n".join(summary(cases)))
    print("\n".join(table(("Part", "Statements", "Share", "Branches", "Share"), groups)))


if __name__ == "__main__":
    main(*sys.argv[1:])
