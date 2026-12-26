# Requirements and their tests

The requirements come from the final instruction of 26 December 2026. "Cases" are the numbers in [TEST_CASES.md](TEST_CASES.md), which names
the exact tests and their last result. "Seen in" says how a person can check it in the application.

| No. | Requirement | Cases | Seen in |
| --- | --- | --- | --- |
| 1 | Three separate portals: Student, Driver, Admin | D-001 to D-024, U-001, Z-004, Z-007, Z-012 | First page and three logins |
| 2 | One email has one account and one role | B-001 to B-026, C-001 to C-019, R-011 | Registration |
| 3 | Only the UET Computer Science email form; no claim that it proves the person | B-001 to B-026 | Registration, README |
| 4 | No email service, codes or verification links | C-020 | No such page exists |
| 5 | The Admin approves each account | A-002, A-015 to A-017, C-001 to C-019, Z-010 | Students and Drivers of the Admin |
| 6 | Exactly one Admin, made with `create_admin` | A-025 to A-027, R-003, R-004 | No registration for the Admin |
| 7 | Cars with 1 to 7 passenger seats, motorcycles with exactly 1 | G-001 to G-034, N-001 to N-019 | Vehicle page |
| 8 | Ride offers with departure, seats, R and L | I-001 to I-017, F-001 to F-034 | Publish a ride |
| 9 | Ride requests with a pickup place and a time | H-001 to H-018, E-001 to E-035 | Find a ride |
| 10 | The destination is UET Gate 3 and cannot be changed | L-001 to L-020 | Every route on the map |
| 11 | Match: pickup distance within R and detour within L | J-001 to J-023, Q-001 to Q-019, P-034 to P-041 | Matching page, Matching Lab |
| 12 | Six variants A, B, C0, C1, C2, D give the same answer | Q-001 to Q-019, W-001 to W-004 | Matching Lab, Benchmark |
| 13 | Order: detour, pickup distance, registration number | J-019 to J-022, Q-013 | Matching page |
| 14 | Bookings: asked, accepted, rejected, cancelled, completed | M-001 to M-019, V-011 | Bookings page |
| 15 | No seat is given twice, also at the same moment | X-001 to X-013, N-001 to N-019, R-018 | Not visible; see the tests with threads |
| 16 | Own data structures and algorithms, no forbidden built-in | O-001 to O-069, P-001 to P-074 | `backend/core`, `backend/algorithms` |
| 17 | Real roads of Lahore from OpenStreetMap | K-001 to K-020 | Road Map of the Admin |
| 18 | MySQL with rules, transactions and migrations | R-001 to R-030 | MySQL Workbench |
| 19 | Passwords, sessions, permissions | A-001 to A-027, S-001 to S-040 | [SECURITY_AUDIT.md](SECURITY_AUDIT.md) |
| 20 | Clear messages when something is wrong | T-001 to T-024, V-001 to V-019, U-007 to U-011 | Every form |
| 21 | Works on a phone and with the keyboard | U-025 to U-036 | Browser |
| 22 | Admin: accounts, vehicles, rides, bookings, audit log | C-001 to C-019, D-001 to D-024, S-037, Z-010, Z-011 | Admin Portal |
| 23 | Local setup with a few commands | Y-001 to Y-022 | README |
| 24 | Benchmark with real measurements | W-001 to W-003 | Benchmark page |
| 25 | Study material for the viva | Not a program part; checked by reading | [dsa-study-guide.md](../dsa-study-guide.md) |

Requirement 25 has no automatic test. Chat, payments and ratings were left out on purpose.
