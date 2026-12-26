# Test plan

Date: 26 December 2026. Tested: the final code on one laptop with Windows 10, Python 3.14.11, NiceGUI 4.2.0 and
MySQL 8.0. The code and the tests were written with an AI assistant at Luqman's request, so these tests are **not** an
independent review.

## What is tested

| Part | How |
| --- | --- |
| Data structures and algorithms | Case by case, random steps against a Python list or dict, against NetworkX, and with small mistakes put into the code |
| Matching, variants A to D | Every map with 3 junctions, 1,500 random maps against NetworkX, 1,200 combinations of place, time, limits, state and vehicle |
| Accounts, rides, bookings | Every step from every state, borders, long random sequences, wrong callers for every function |
| MySQL | A real server. Every rule is broken on purpose, connections are cut, migrations and backups are repeated |
| Actions at the same moment | Real threads with real transactions |
| Pages | A simulated browser in pytest, and real Chrome and Edge with mouse and keyboard |
| Security | Wrong roles, foreign ids, changed cookies, SQL and HTML in text, log files, static checks |
| Setup | Empty folder, empty database, wrong settings, scripts, restart |
| Speed | 2,001 accounts and 5,000 past bookings; 5,000 students in one search. The six variants have their own benchmark |

## Ways of testing

- **Everything** where the number is small: all 729 maps with 3 junctions and roads of 1 or 2 m, all 60 steps between booking states, all pages for all roles.
- **Borders**: one below, exactly at and one above each limit.
- **Combinations**: four places, five times, six pairs of limits, five states and two vehicles, all together.
- **Random input with fixed seeds** (Hypothesis with `derandomize=True`, and numbered seeds), so every run is the same and can be repeated.
- **Comparison** with a second program: NetworkX, brute force, a Python list or dict, or a SQL count.
- **Mistakes on purpose** (`backend/tests/qa/mutation.py`): the tests have to notice them. They are made in temporary copies only.
- **Rules over all tables** (`backend/tests/qa/reconcile.py`): 13 rules, checked after ride and booking tests and after the browser tests.

## Test data

Only made-up people such as `2099cs001`. Tests use databases with `test` in the name on a separate MySQL server (port 3307), which holds
nothing else. The normal server of the laptop was not used. The conftest empties the test tables before each test.

## A defect

Reproduce, find the cause, correct the cause, add a test that fails without the correction, run the related tests, run everything.
Critical and High defects have to be corrected before the end. See [KNOWN_ISSUES.md](KNOWN_ISSUES.md).

## Run it again

```powershell
.venv\Scripts\python -m pytest
```

```powershell
.venv\Scripts\python -m backend.tests.browser.run chrome
```

The second command needs `MYSQLDATABASE` with an own test database. `mutation dsa`, `mutation services` and `performance` in
`backend/tests/qa` are started in the same way. The two tests of `create_local_database` need a MySQL root login in
`ROUTEMATES_TEST_ROOT_PASSWORD` and are skipped without it.

## Not possible here

Firefox (not installed), a real phone, a real screen reader, Railway with https, a test by somebody outside the project.
