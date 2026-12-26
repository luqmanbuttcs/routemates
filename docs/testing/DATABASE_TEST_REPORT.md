# Database test report

A real MySQL 8.0 server was used, on its own port with only test databases. Nothing was replaced by a stand-in.

| Topic | What was done | Tests |
| --- | --- | --- |
| New database, second start, two applications starting together | All tables appear once, nothing changes the second time | `test_r001_r002...`, `test_two_applications...` |
| Migration that fails in the middle | It is not marked as done and works after the correction | `test_r025...` |
| Table of the first version | Left alone | `test_r024...` |
| Foreign keys, required columns, UNIQUE and CHECK rules | Each one was broken with direct SQL, and MySQL refused each time | `test_r010...` to `test_r016...` |
| Error in the middle of an acceptance | The seat, the request and the booking are as before | `test_r017_r018...` |
| Connection cut by another connection during a booking | Nothing half saved. The next action works | `test_r019_r020...` |
| Deadlock | A real one between two connections. The action is repeated once, and nothing happens twice | `test_a_deadlock...`, `test_a_real_deadlock...` |
| MySQL is not there at the start | The pages say so. After it is back, Try again is enough | `test_v004...`, and by hand, see [mysql-stop.txt](evidence/mysql-stop.txt) |
| Connections | None stays open after success or failure | `test_r021...` |
| Quotes, SQL words and `%` in every text | Saved as text | `test_r022...` |
| Indexes | EXPLAIN of the main searches | `test_r023...` |
| Backup and restore | Same rows in every table. A damaged file changes nothing | `test_r026...`, `test_restore...` |
| Rights | The user of the application cannot read other databases and is not root | `test_the_application_user...`, `test_local_database_script...` |

## Rules over all tables

`reconcile.py` looks for rows that break one of 13 rules, for example: free seats plus accepted bookings are the offered seats, a request is
BOOKED exactly when one booking is ACCEPTED, a motorcycle has one seat, there is one Admin. It ran

- after ride and booking tests, and after every step of 7 random sequences with 120 steps each,
- after tests with many threads,
- after the complete runs in Chrome and Edge,
- after the performance test with 5,000 past bookings.

It never found a row in the last runs.

## Mistakes on purpose in the services

`mutation.py services` put 56 mistakes into copies of the services, for example no check of the seats, no lock on the login or a wrong order
of the matches. The first run noticed 51 ([list](evidence/mutation-services-first-run.csv)). The other 5 were second checks that another check
hides in normal use, and the order of offers with different detours. Tests for these 5 are in `test_guards.py`. Now all
**56 of 56** are noticed ([list](evidence/mutation-services.csv)). 56 chosen mistakes are a sample, not a proof.

## Before the tests

No existing database was used or deleted. The normal MySQL server of the laptop was not touched, so there was nothing to back up there.
