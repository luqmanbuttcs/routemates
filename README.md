# RouteMates

**Carpooling to UET Lahore, matched on real roads with our own data structures and algorithms.**

![Python 3.14](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)
![NiceGUI 4.2](https://img.shields.io/badge/NiceGUI-4.2-1f4e79)
![MySQL 8.0](https://img.shields.io/badge/MySQL-8.0-4479A1?logo=mysql&logoColor=white)
![Map data OpenStreetMap](https://img.shields.io/badge/Map%20data-OpenStreetMap-7EBC6F?logo=openstreetmap&logoColor=white)

RouteMates helps Computer Science students of UET Lahore share the ride to campus, Gate 3. Drivers offer free seats in a car or on
a motorcycle. Students ask for a seat. RouteMates finds the people whose routes already fit together, and shows the ride with the
smallest extra distance for the driver first.

It is the final lab project of Data Structures and Algorithms (CSC-200L). It is not an official service of UET.

![Landing page with the three portals](docs/images/screens/landing.png)

## Contents

- [What it does](#what-it-does)
- [Screenshots](#screenshots)
- [How the matching works](#how-the-matching-works)
- [Data structures and algorithms](#data-structures-and-algorithms)
- [Benchmark](#benchmark)
- [Architecture](#architecture)
- [Getting started](#getting-started)
- [Testing](#testing)
- [Security](#security)
- [Project structure](#project-structure)
- [Documentation](#documentation)
- [Limits](#limits)
- [Team and credits](#team-and-credits)

## What it does

| Portal | What people do there |
| --- | --- |
| **Student** | Register, find a ride, compare the offers, ask for a seat, follow and cancel bookings |
| **Driver** | Register with a car or motorcycle, offer a ride with own limits, see matching passengers, accept or reject them, complete rides |
| **Admin** | Approve accounts and vehicles, suspend accounts, manage rides and bookings, read the audit log, compare the matching algorithms |

- One email has one role, and every new account waits until the Admin approves it.
- A car takes 1 to 7 passengers and a motorcycle takes one.
- A seat is never given away twice, also when several people press the button at the same moment.
- The map has 7,723 junctions and 15,814 one-way road pieces of Lahore, exported from OpenStreetMap.

## Screenshots

| Student: matching rides | Driver: offer and passengers |
| --- | --- |
| ![A student compares two matching rides](docs/images/screens/student-matching-rides.png) | ![A driver sees bookings and matching passengers](docs/images/screens/driver-offer-and-passengers.png) |

| Admin: drivers | Admin: road map |
| --- | --- |
| ![The Admin manages the drivers](docs/images/screens/admin-drivers.png) | ![The road map used for every distance](docs/images/screens/admin-road-map.png) |

## How the matching works

The detour is the extra distance a driver `d` has to drive to pick up a student `p` on the way to UET:

```text
detour(d, p) = dist(d, p) + dist(p, UET) - dist(d, UET)
```

All distances follow the roads and their one-way directions. A student fits a driver when

- the way to the pickup is not longer than the driver's limit **R**: `dist(d, p) <= R`
- the detour is not longer than the driver's limit **L**: `detour(d, p) <= L`
- the offer has a free seat, and both want to leave at most 30 minutes apart

The smallest detour comes first, then the shortest way to the pickup.

The same problem is solved in six ways, from the simplest to the most optimized. All six must give the same answer:

| Variant | Idea |
| --- | --- |
| **A** | One Dijkstra search for the driver and one for every student |
| **B** | One search from the driver, and one saved search backwards from UET |
| **C0** | B, after removing students who are too far away in a straight line |
| **C1** | C0, and the search stops at the distance R |
| **C2** | C1, and roads whose detour is already above L are not followed |
| **D** | C2, with a grid that finds nearby students, and an early stop when all of them are settled |

## Data structures and algorithms

The matching core uses no `dict`, `set`, `heapq`, `deque`, `bisect`, `sorted()` or graph library. Everything below is in
[`backend/core`](backend/core), [`backend/algorithms`](backend/algorithms) and [`backend/matching`](backend/matching).

| Structure or algorithm | What RouteMates uses it for |
| --- | --- |
| Graph (adjacency list) | The roads of Lahore, and the same roads turned around |
| Linked list | Roads that leave a junction, chains of the hash table, people in a grid cell |
| Hash table | From junction id to graph number, area names, cells of the grid |
| Min-heap | The next closest junction in Dijkstra |
| Circular queue | The waiting junctions in BFS |
| Stack | Puts the roads of a route into driving order |
| BFS | Which junctions can reach UET at all |
| Dijkstra | Shortest distances and routes, `O((V + E) log V)` for a full search |
| Haversine | Straight-line distance, to remove students early |
| Merge sort | Ranks the matches, `O(n log n)` |
| Binary search | The detour slider on the driver's page, `O(log n)` |

The [DSA guide](docs/dsa-study-guide.md) explains each one with its source, a dry run and its complexity.

## Benchmark

Average time for one driver on one laptop (Intel Core i7-8550U), with 10 drivers, R = 4 km and L = 2 km. Median of 3 runs.

| Variant | 50 students (ms) | 200 students (ms) | 500 students (ms) | Junctions visited, 500 students |
| --- | --- | --- | --- | --- |
| A | 4,552.56 | 16,793.02 | 41,922.20 | 3,716,950 |
| B | 85.23 | 84.90 | 78.52 | 7,570 |
| C0 | 83.62 | 85.82 | 78.93 | 7,570 |
| C1 | 2.33 | 2.33 | 2.35 | 249 |
| C2 | 1.17 | 1.18 | 1.17 | 145 |
| D | 1.83 | 1.83 | 1.67 | 145 |

![Time of the six variants on a logarithmic axis](docs/images/benchmark-time.png)

All variants found the same matches in the same order. C2 was the fastest here, not D: the grid costs a little time, and with these
limits D could not stop earlier. [Benchmark results](docs/benchmark-results.md) has the settings, more numbers and the explanation.

## Architecture

RouteMates is one Python application. The pages never talk to MySQL or to the algorithms directly.

```mermaid
flowchart LR
    P[Student, Driver, Admin] --> UI["Pages<br>ui/"]
    UI --> S["Services<br>permissions, rides, bookings"]
    S --> M["Matching<br>variants A to D"]
    M --> C["Own data structures<br>and algorithms"]
    S --> ST["Storage"]
    ST --> DB[(MySQL)]
    CSV["Road map<br>CSV files"] --> C
```

| Part | Technology |
| --- | --- |
| Language | Python 3.14.11 |
| Web pages | NiceGUI 4.2, written only in Python |
| Database | MySQL 8.0 with MySQL Connector/Python |
| Passwords | Argon2id |
| Map | OpenStreetMap data, shown with Leaflet |

[Architecture](docs/architecture-update.md) has the database diagram and the flowcharts.

## Getting started

These steps are for Windows and PowerShell. You need [Python 3.14](https://www.python.org/downloads/),
[MySQL Community Server 8.0](https://dev.mysql.com/downloads/mysql/) and [Git](https://git-scm.com/downloads).
The MariaDB of XAMPP is a different program and was not tested.

**1. Download and install**

```powershell
git clone https://github.com/luqmanbuttcs/routemates.git
cd routemates
py -3.14 -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
```

**2. Create the database and the Admin**

```powershell
.venv\Scripts\python -m backend.scripts.create_local_database
.venv\Scripts\python -m backend.scripts.create_admin
```

The first command asks for the MySQL root password once. It creates the databases and a separate MySQL user, and writes the settings to
`.env`. The second one asks for the email and password of the only Admin.

**3. Add made-up people (optional)**

```powershell
.venv\Scripts\python -m backend.scripts.seed_demo
```

It asks for one password for all 12 people. The Students are `2099cs001` to `2099cs008` and the Drivers `2099cs101` to `2099cs104`, all
`@student.uet.edu.pk`.

**4. Start**

```powershell
.venv\Scripts\python main.py
```

Open <http://127.0.0.1:8080>. The tables are created and updated at every start.

### Other commands

| What | Command |
| --- | --- |
| New Admin password | `.venv\Scripts\python -m backend.scripts.create_admin --reset-password` |
| Backup | `.venv\Scripts\python -m backend.scripts.backup` |
| Restore into an empty database | `.venv\Scripts\python -m backend.scripts.backup --restore backups\<file>.json` |
| Benchmark, about half an hour | `.venv\Scripts\python -m backend.benchmark.run_benchmark` |
| Charts of the benchmark | `.venv\Scripts\python -m backend.benchmark.make_charts` |
| New road map, after `pip install -r requirements-map.txt` | `.venv\Scripts\python -m backend.scripts.export_map --roads main` |

### If something goes wrong

| Message or problem | What to do |
| --- | --- |
| STORAGE_SECRET is missing | Run `create_local_database`, or copy `.env.example` to `.env` and fill it in |
| Could not reach the MySQL server | Start the MySQL80 service in Windows Services, then press Try again on the page |
| MySQL refused the user name or password | Rename `.env` and run `create_local_database` again. It gives the MySQL user a new password |
| Your account is waiting for approval | Log in as Admin and approve it under Students or Drivers |
| Too many wrong logins | Wait 15 minutes |
| A Student or Driver forgot the password | The Admin opens the account, chooses Reset password, and gives the person the temporary password |
| The port is already in use | Change `PORT` in `.env` |
| The map background is empty | The background needs internet. Roads, routes and matching work without it |
| No ride fits | Compare the times (30 minutes) and use a larger R or L |

## Testing

```powershell
.venv\Scripts\python -m pytest
```

The tests need MySQL and use their own database. `.venv\Scripts\python -m pytest backend/tests/dsa` runs only the DSA tests, without MySQL.

Results of the last complete run, 26 December 2026, on one laptop:

| Check | Result |
| --- | --- |
| Automated tests | 923 of 923 passed |
| Complete runs of the three portals in Chrome and in Edge | 66 of 66 checks passed in each |
| Coverage, tests and browser runs together | 98.8 % of the statements, 95.6 % of the branches |
| Test scenarios | 693 of 703 passed, 0 failed, 1 blocked, 9 not run |

The DSA code was also compared with NetworkX, which is used only in the tests. The [final report](docs/testing/FINAL_ACCEPTANCE_REPORT.md) and the
[known issues](docs/testing/KNOWN_ISSUES.md) say what was not tested.

## Security

- Passwords are saved only as Argon2id hashes. Logins are limited after several wrong passwords.
- Every page and every action checks the role again. Nobody can open or change the records of another person.
- SQL always uses parameters. The application does not use the MySQL root account.
- Secrets are only in `.env`, which is not part of this repository.

The [security audit](docs/testing/SECURITY_AUDIT.md) lists what was tried. Nobody outside the project has tested the security yet.

## Project structure

```text
main.py              starts the application
ui/                  pages of the three portals, and the guard that protects them
backend/
  core/              own data structures
  algorithms/        BFS, Dijkstra, haversine, merge sort, binary search
  matching/          detour, grid and the six variants
  services/          accounts, vehicles, rides, bookings, Admin actions
  storage/           MySQL, migrations and map files
  data/              road map, areas and benchmark results
  scripts/           setup, demo data, backup and map export
  benchmark/         benchmark and charts
  tests/             DSA, application, deeper checks and browser runs
docs/                guides, reports and screenshots
```

## Documentation

| Document | Content |
| --- | --- |
| [Architecture](docs/architecture-update.md) | System, database, flowcharts, security |
| [DSA guide](docs/dsa-study-guide.md) | Sources, dry runs, complexity, viva questions |
| [Benchmark](docs/benchmark-results.md) | The six variants with 50, 200 and 500 students |
| [Test reports](docs/testing/FINAL_ACCEPTANCE_REPORT.md) | What was tested, defects, open points |
| [Acceptance](docs/acceptance.md) | What is finished and how it was checked |
| [Proposal addendum](docs/proposal-addendum.md) | Changes to the project proposal. Approval is pending |
| [Deployment](docs/phases/RouteMates%20Phase%208%20Deployment.md) | Steps for Railway. Not deployed yet |

`docs/phases` holds the plans of the eight project phases. Some of them describe the first version without accounts.

## Limits

- The email format does not prove who somebody is. The Admin has to check that.
- The map holds the main roads of a 15 km circle. It knows no traffic, closed roads or small streets.
- A match looks at one student at a time. The route for several passengers in one car is not planned.
- A ride is completed when the driver presses the button. Nobody checks that it took place.
- There are no payments, chat, live positions or ratings.
- Use made-up people until privacy rules for real students are agreed.

Ideas for later: one route for several passengers, return trips from UET, and more roads.

## Team and credits

**Muhammad Luqman Butt** and **Fareena Zafar**, Computer Science, UET Lahore.

- The code, including the data structures and algorithms, was written with an AI assistant at the team's direction.
- Main source for the algorithms: Cormen, Leiserson, Rivest and Stein, *Introduction to Algorithms*, 4th edition.
- Map data: © OpenStreetMap contributors, [Open Database License](https://www.openstreetmap.org/copyright).

No licence has been chosen for the code yet.
