# Acceptance, 26 December 2026

"Verified" means that automated tests or a run in Chrome and Edge checked it on the laptop. Nothing was checked online.

| Area | State | How it was checked, or what is missing |
| --- | --- | --- |
| Student Portal | COMPLETE AND VERIFIED | `test_rides.py`, `test_pages.py`, full trip in Chrome |
| Driver Portal | COMPLETE AND VERIFIED | The same, with a car driver and a motorcycle driver |
| Admin Portal | COMPLETE AND VERIFIED | `test_admin_and_storage.py`; approval, suspension and Matching Lab in Chrome |
| Role Separation | COMPLETE AND VERIFIED | Every portal page was requested without login and with each wrong role |
| Eligibility | COMPLETE AND VERIFIED | The email format only. It does not prove who somebody is |
| Email Services | COMPLETE AND VERIFIED | Left out on purpose: no SMTP, codes or email links in the code |
| Car Support | COMPLETE AND VERIFIED | 1 to 7 passenger seats, checked by the service and by MySQL |
| Motorcycle Support | COMPLETE AND VERIFIED | Exactly one passenger, checked by the service and by MySQL |
| Database | COMPLETE AND VERIFIED | Real MySQL 8.0: migrations, constraints, rollback, backup and restore |
| Authentication | COMPLETE AND VERIFIED | Argon2id, sessions, time limits, login limits |
| Authorization | COMPLETE AND VERIFIED | Other people's ids and wrong roles are refused by the services |
| DSA | COMPLETE AND VERIFIED | `backend/tests/dsa`, also against NetworkX |
| Matching | COMPLETE AND VERIFIED | All six variants equal brute force; hand-calculated cases |
| Routing | COMPLETE AND VERIFIED | From all 27 areas: roads connect, lengths add up, arrival on the side of Gate 3. Main roads only |
| Booking | COMPLETE AND VERIFIED | Every state change, also the forbidden ones |
| Seat Management | COMPLETE AND VERIFIED | 8 bookings accepted at the same moment for 2 seats: exactly 2 succeed |
| UI/UX | COMPLETE AND VERIFIED | 31 pages at 8 sizes in Chrome and Edge, every control used, accessibility rules checked. Not tested in Firefox or on a real phone |
| Testing | COMPLETE AND VERIFIED | 923 of 923 automated tests, 66 of 66 checks in Chrome and in Edge. 693 of 703 scenarios passed, 1 blocked, 9 not run. See [the final report](testing/FINAL_ACCEPTANCE_REPORT.md) |
| Benchmark | COMPLETE AND VERIFIED | 50, 200 and 500 students, 10 drivers, 3 runs. All variants gave the same matches |
| Documentation | COMPLETE AND VERIFIED | Phase documents 1 to 7 describe the first version and say so at the top |

Open: the supervisor has not answered [the proposal addendum](proposal-addendum.md) yet.

Not part of this table: the application is **not deployed**, and nobody outside the team has tested its security.
