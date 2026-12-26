# Final acceptance report

26 December 2026. All numbers come from the saved results of the last runs and are written by `make_reports.py`.

## Decision

**READY WITH LIMITATIONS.** All main workflows of the three portals work on the laptop, and no Critical or High defect is open. The limitations are outside the main workflows: nothing is deployed, Firefox and a real phone were not tested, and the setup on the laptop's own MySQL server still has to be done by Luqman. They do not prevent a demonstration on the laptop.

## Scenarios

| Module | Scenarios | Passed | Failed | Blocked | Not Run |
| --- | --- | --- | --- | --- | --- |
| Authentication | 27 | 27 | 0 | 0 | 0 |
| UET Email Validation | 26 | 26 | 0 | 0 | 0 |
| Account Management | 20 | 20 | 0 | 0 | 0 |
| Authorization | 24 | 24 | 0 | 0 | 0 |
| Student Portal | 39 | 39 | 0 | 0 | 0 |
| Driver Portal | 39 | 39 | 0 | 0 | 0 |
| Car and Motorcycle | 34 | 34 | 0 | 0 | 0 |
| Ride Requests | 18 | 17 | 0 | 0 | 1 |
| Ride Offers | 41 | 41 | 0 | 0 | 0 |
| Matching | 52 | 51 | 0 | 0 | 1 |
| Routing and Map | 40 | 40 | 0 | 0 | 0 |
| Booking | 19 | 19 | 0 | 0 | 0 |
| Seat Management | 19 | 19 | 0 | 0 | 0 |
| DSA Structures | 69 | 65 | 0 | 0 | 4 |
| Algorithms | 74 | 74 | 0 | 0 | 0 |
| Database | 31 | 31 | 0 | 0 | 0 |
| Security | 40 | 40 | 0 | 0 | 0 |
| UI/UX | 37 | 35 | 0 | 1 | 1 |
| Concurrency | 13 | 13 | 0 | 0 | 0 |
| Local Setup | 41 | 39 | 0 | 0 | 2 |
| **Total** | 703 | 693 | 0 | 1 | 9 |

Blocked and not run cases have their reason in [TEST_RESULTS.md](TEST_RESULTS.md).

## What was run

| Run | Result |
| --- | --- |
| Automated tests (pytest) | 923 of 923 passed, 0 skipped |
| Chrome/159.0.8154.113 | 66 of 66 checks passed, 501 of 501 controls used |
| Edg/159.0.4402.78 | 66 of 66 checks passed, 501 of 501 controls used |
| Mistakes put into copies of the DSA code | 263 of 289 noticed. The rest changes no answer |
| Mistakes put into copies of the services | 56 of 56 noticed |
| Coverage of all code, pytest and browsers | 98.8 % of the statements, 95.6 % of the branches |
| Coverage of the DSA code | 99.8 % of the statements, 99.4 % of the branches |
| Components in the inventory | 485, of which 16 have no automated test: the benchmark scripts and the map export, which run by hand |

The number of scenarios is not the number of tests. One scenario can need several tests, and one test can check several scenarios.

## Defects

16 defects were found and corrected: 3 High, 8 Medium, 5 Low. The open points are Low and documented. See [KNOWN_ISSUES.md](KNOWN_ISSUES.md).

## Seven points of view

| Person | What was checked |
| --- | --- |
| Student | Register, wait, log in, search, ask, withdraw, follow the state, give the seat back, history |
| Driver with a car | Register, publish, matches, accept, reject, several passengers, change, complete |
| Driver with a motorcycle | Always one seat; full after one acceptance; free again after a cancellation |
| Admin | Approve, reject, suspend, reactivate, close, vehicles, rides, bookings, password, log, Matching Lab |
| Attacker | Wrong roles, foreign ids, cookies, SQL, HTML, guessing, rubbish. See [SECURITY_AUDIT.md](SECURITY_AUDIT.md) |
| Database checker | 13 rules over all tables after each kind of test. See [DATABASE_TEST_REPORT.md](DATABASE_TEST_REPORT.md) |
| Professor | Own structures without forbidden built-ins, compared with NetworkX. See [DSA_TEST_REPORT.md](DSA_TEST_REPORT.md) |

## What remains unverified

- Railway, https, Firefox, a real phone, a real screen reader, long use, an outside security test.
- `create_local_database` and `create_admin` on the laptop's own MySQL server, because only Luqman has the root password.
- These tests were written by the same AI assistant as the code. They cannot replace a check by both students, and they do not show that no defect is left.
