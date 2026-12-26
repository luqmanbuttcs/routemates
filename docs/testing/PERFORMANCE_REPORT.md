# Performance report

Generated from [performance.json](evidence/performance.json). Measured on 26 December 2026 on one laptop with a local MySQL, by
`python -m backend.tests.qa.performance` (seed 26122026). Other computers and a server on the internet give other times.

The database held 2,001 made-up accounts, 5,000 past bookings, 1,500 open requests and 500 open offers.

## Services

| Action | Middle time (ms) | 95 % below (ms) | SQL statements | Connections |
| --- | --- | --- | --- | --- |
| matches for an offer (300 requests that morning) | 67.3 | 135.1 | 3 | 2 |
| matches for a request (100 offers that morning) | 271.8 | 314.3 | 3 | 2 |
| requests of a student | 33.4 | 43.3 | 1 | 1 |
| bookings of a student | 33.3 | 34.6 | 1 | 1 |
| bookings of a driver | 33.3 | 39.1 | 1 | 1 |
| Admin: numbers of the dashboard | 47.1 | 63.4 | 2 | 1 |
| Admin: list of 1,500 students | 33.9 | 58.4 | 2 | 1 |
| Admin: search in the bookings | 67.7 | 141.0 | 2 | 1 |

No page sends one statement for each row.

## Pages

The time until the whole HTML arrived, 10 calls each. Drawing in the browser comes on top.

| Page | Middle time (ms) | Slowest (ms) | Size (KB) |
| --- | --- | --- | --- |
| `/` | 16.2 | 25.3 | 543 |
| `/student` | 137.2 | 216.5 | 18 |
| `/student/notifications` | 103.4 | 176.3 | 15 |
| `/student/requests/ID` | 523.4 | 639.6 | 19 |
| `/driver` | 219.5 | 275.7 | 19 |
| `/driver/offers/ID` | 320.1 | 398.4 | 43 |
| `/admin` | 152.7 | 242.5 | 22 |
| `/admin/students` | 139.1 | 307.3 | 160 |
| `/admin/bookings` | 150.2 | 189.1 | 142 |
| `/admin/map` | 207.4 | 448.1 | 19 |

20 students opened their dashboard at the same moment: all were answered: yes. Middle time 395 ms, the last one after 427 ms.

## 5,000 students in one search

Ten drivers, R = 4 km, L = 2 km. Between 1 and 223 matches. Searches in which B, C0, C1, C2 and D did not agree: 0. A was left out, because it already needs about 42 s for 500 students.

| Variant | Middle time (ms) | Slowest (ms) |
| --- | --- | --- |
| B | 90.5 | 93.5 |
| C0 | 99.2 | 215.6 |
| C1 | 6.0 | 10.5 |
| C2 | 4.4 | 7.9 |
| D | 3.2 | 6.2 |

The official comparison of all six variants with 50, 200 and 500 students is in [benchmark-results.md](../benchmark-results.md). It was not changed by the tests.

## Road map and memory

- The map is loaded once, in 0.65 s, and takes 29.9 MB of Python objects. It was loaded again 0 times during the searches.
- Start of the application until it answers: 2.7 s.
- Memory of the program after 0, 600, 1,200, 1,800, 2,400 and 3,000 searches: 118.1, 118.1, 118.3, 118.2, 118.2, 118.2 MB.
- Memory of the server after the page tests: 319.9 MB; after 300 more pages: 379.9 MB; 75 seconds later: 375.7 MB. Most of it was not given back in that time. Whether it keeps growing over days was not measured.
- Broken rules in the database afterwards: 0.

## Limits

One process answers all visitors. Every action opens its own short connection to MySQL. Our own parallel test runs opened so many that Windows had no
free port for a moment, so the application now waits and tries again. Days of use, hundreds of visitors and Railway's 0.5 GB were not tested.
