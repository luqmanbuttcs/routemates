# RouteMates Phase 7: Testing and Fixing

Dec 25, 2026 · @Luqman Butt

> **First version:** this page describes the version without accounts, up to commit `2d23772`. The present application has three portals and
> bookings. See [the architecture](../architecture-update.md). The data structures, variants and hand-calculated cases here are still valid.

> **Updated 26 Dec 2026:** RouteMates now uses NiceGUI, MySQL and Railway. The test cases here still apply. Where this page still says
> Flask, HTML/CSS/JavaScript or PythonAnywhere, follow [the architecture update](../architecture-update.md).

> **Changed on 26 Dec 2026:** Luqman decided that an AI assistant writes the DSA code. Where this page says that
> the students write it themselves, that was the earlier plan. See [the DSA guide](../dsa-study-guide.md).

## What this phase covers

### Objective

Test the complete RouteMates website, fix what is wrong, and collect the results the course asks for: test cases, benchmark results and a complexity analysis.

Test from the bottom up. A wrong Dijkstra makes every screen above it look wrong.

1. Data structures, algorithms and variants (section 1)
2. Screens, forms and data (sections 2 to 6)
3. Phone width, security and addresses (sections 7 to 9)
4. Benchmark and complexity (sections 10 and 11)
5. Fix, retest and submit (sections 12 to 14)

In every table, write what really happened under Actual, then Pass or Fail. These tables go straight into your final report.

A suggested small task for Fareena: run sections 2, 3 and 7 by hand and take the screenshots.

## 1. DSA Correctness Testing

This section is not in the SaaS example. It comes first because it is what the course grades.

Run all automatic tests from the main `routemates` folder:

```
.venv\Scripts\python -m pytest -v
```

### Small test maps

Use the first small map from Phase 6, with Ali as the driver. The riders are Sara, Hamza, Ayesha, Bilal and one student at junction 6. Run every row with all six variants.

| Test | R (m) | L (m) | Expected matches, in order | Actual | Result |
| --- | --- | --- | --- | --- | --- |
| D1 Normal | 4000 | 2000 | Sara, Hamza, Ayesha |  |  |
| D2 Detour exactly at the limit | 4000 | 1900 | Sara, Hamza, Ayesha |  |  |
| D3 Limit one metre lower | 4000 | 1899 | Sara, Hamza |  |  |
| D4 Pickup exactly at the radius | 2000 | 2000 | Sara, Ayesha |  |  |
| D5 Radius one metre lower | 1999 | 2000 | Ayesha |  |  |
| D6 Everyone reachable | 3500 | 2900 | Sara, Hamza, Ayesha, Bilal |  |  |
| D7 R = 0 | 0 | 2000 | None |  |  |
| D8 L = 0 | 4000 | 0 | None |  |  |
| D9 R = 0 with a rider added at Ali’s junction | 0 | 0 | Only that rider |  |  |
| D10 Unreachable home | 4000 | 2000 | The student at junction 6 never appears |  |  |
| D11 No riders at all | 4000 | 2000 | None, without an error |  |  |
| D12 Driver at junction 6 | 4000 | 2000 | The “can’t reach UET” message |  |  |

Now use the second small map from Phase 6, with the driver at junction 0. The numbers are the last three digits of the registration number.

| Test | R (m) | L (m) | Expected matches, in order | Actual | Result |
| --- | --- | --- | --- | --- | --- |
| D13 Equal detours | 4000 | 2000 | 912, 910, 911 |  |  |
| D14 Detour exactly at the limit | 4000 | 500 | 912, 910, 911 |  |  |
| D15 Limit one metre lower | 4000 | 499 | None |  |  |
| D16 Radius exactly 1000 | 1000 | 500 | 912 |  |  |
| D17 Radius one metre lower | 999 | 500 | None |  |  |
| D18 One-way road, large limits | 20000 | 20000 | 912, 910, 911, 913 (detour 19400) |  |  |
| D19 Driver at junction 6 | 4000 | 2000 | The “can’t reach UET” message |  |  |

Also test an empty graph: loading it gives a clear message, not a crash.

These expected answers come from the road tables, not from your code. They were also checked with a separate test program.

### Every variant against A, and A against an independent answer

The proposal promises that every variant returns the same matches as brute-force variant A on every test case. That proves the variants agree. It does not prove that A is right, so check A separately.

1. Make at least 100 random cases on small maps, with different students, R and L. Include one-way roads, separate pieces, shared junctions, and some limits exactly equal to a real distance.
2. Use a fixed random seed and give each case a number, so that a failing case can be repeated.
3. For each case, compare the full ranked list of B, C0, C1, C2 and D with A.
4. For each case, also compare A with an answer calculated without your code. A test file may use the shortest paths of `networkx` for this, because the course rules apply to `core/`, `algorithms/` and `matching/`, not to tests. It was installed with OSMnx in Phase 5.
5. Write down: seed, cases run, cases that matched, cases that did not.

For every case that does not match, the test must print:

- the case number and seed,
- the roads of the map, and where the driver and passengers live,
- R and L,
- the expected list and the actual list.

Then add the suspected cause yourself. Never change an expected answer to make a test pass.

Then repeat with about 10 drivers on the real Lahore map. If a variant disagrees, read the eight details in Phase 6 before changing the code.

## 2. Functional Testing

The filled rows in sections 2, 4, 5 and 8 were checked in the real application on 26 December 2026 by the AI assistant, with made-up students
and a separate test database. Empty rows were not checked by hand. Without internet (all outside addresses blocked in the browser) the results, pins and route still
appeared, and only the map background was missing.

| Test | Steps | Expected | Actual | Result |
| --- | --- | --- | --- | --- |
| F1 Navigation | Open every link in the navigation bar | Right page, and the current link is highlighted |  |  |
| F2 Add student | Add a rider with correct values | Success message, and the rider is in the list | 2099-CS-777 saved with the area Saddar | Pass |
| F3 Edit student | Change the home of a rider | New area in the list and new pin on the map | Area changed from Shahdara Bagh to Saddar in the list and in MySQL, pin moved | Pass |
| F4 Delete student | Delete, then confirm | The student is gone | Rider gone from the list, MySQL went from 120 to 119 rows | Pass |
| F5 Cancel delete | Delete, then cancel | Nothing changes | The Keep button closed the question, the list did not change | Pass |
| F6 Search | Search an existing and a missing registration number | Student shown; clear “not found” message | 2099-CE-116 shown; 2099-ZZ-1 gave Student not found | Pass |
| F7 Undo | Undo an add, an edit, a delete and a limit change | Each one is reversed, newest first | By hand: limit change, delete and edit, newest first. Undo of an add: automated test | Pass |
| F8 Queue | Add three drivers, then process one at a time | They are served in the order they were added | 2099-CE-116, then 2099-CE-16, in the order added | Pass |
| F9 Find a match | Choose a driver and press Find Matches | Ranked results with the smallest detour first | 5 riders with detours 0.00, 0.00, 0.25, 0.79 and 1.45 km | Pass |
| F10 Select a match | Select each match | Its route is highlighted on the map |  |  |
| F11 Detour filter | Lower the highest detour | List and map show only matches within it | With 0.5 km, 3 of the 5 riders stayed | Pass |
| F12 Match details | Open one match | Calculation is correct when done by hand | 1135 + 4741 - 5876 = 0 m | Pass |
| F13 Benchmark page | Open it and export the CSV | Values match the saved benchmark file | Exported file identical to benchmark.csv | Pass |

If a listed screen was not finished, write “Not built” instead of leaving it out.

## 3. Field Validation Testing

Test each value on the form, then send the same wrong value directly to the backend (section 9).

| Field | Values to try | Expected | Actual | Result |
| --- | --- | --- | --- | --- |
| Registration number | Empty, only spaces, one that exists | Clear error, nothing saved |  |  |
| Name | Empty, 200 letters, Urdu letters | Error when empty; long and Urdu names do not break the page |  |  |
| Home | None chosen, unknown area, a point far from Lahore | Clear error or a clear warning |  |  |
| Role | None chosen | Clear error |  |  |
| Seats | -1, 0, 2.5, abc, 999 | 0 is accepted; the others are rejected |  |  |
| R and L | -1, 0, 2.5, abc, nan, inf, empty, 10000 | 0 and 2.5 are accepted; the page still works for a very large value, also with variant D |  |  |

Decide the highest number of seats yourself, for example 7, and write it in the README.

## 4. Data Correctness & Database Testing

Check the real database, not only the message on the screen. Open MySQL Workbench and run `SELECT * FROM routemates.students;`, or save a copy as CSV:

```
.venv\Scripts\python -m backend.scripts.backup_students
```

| Test | Expected | Actual | Result |
| --- | --- | --- | --- |
| B1 Add a student | The row has exactly the values you typed | Name, area, role and junction of 2099-CS-777 as entered | Pass |
| B2 Edit a student | The row changes, and there is no second row | Row changed, still one row | Pass |
| B3 Delete, then undo | The row disappears, then returns with the same values | Row of 2099-CE-104 returned with the same values | Pass |
| B4 Same registration number twice | Only one row | Message that the number already exists, one row | Pass |
| B5 Restart the server | All students are still there; the queue and undo history are empty | 121 students kept, undo and results empty. Empty queue: automated test | Pass |
| B6 Road distances | Five routes from different areas to UET, one of them using a one-way road, have about the same length on openstreetmap.org directions and use roads that a car can really drive |  |  |

For B6, small differences are normal, because the map was exported on one day and leaves out service lanes. If you exported with `--roads main`, expect larger differences.

## 5. Dependent Feature Testing

Test what happens to one part when another part changes.

| Test | Expected | Actual | Result |
| --- | --- | --- | --- |
| P1 Move a rider closer, then match again | The new detour is used, also in variant D |  |  |
| P2 Delete a rider, then match again | The rider is gone from the results | 2099-CE-104 gone, the other 4 riders stayed | Pass |
| P3 Undo that delete, then match again | The rider is back in the results |  |  |
| P4 Delete a driver who is waiting in the queue | A clear message when the request is processed, no crash | Message that the driver was deleted while waiting, request removed | Pass |
| P5 Change a driver’s seats to 0 | The car is full message appears |  |  |
| P6 Change R or L after viewing results | A new search uses the new values | R = 0 gave no rider, R = 4 km gave riders again | Pass |
| P7 Open old results after a rider is deleted | The page still opens, without an error | Old details page still opened | Pass |

## 6. End-to-End Testing

The SaaS example has five panels. RouteMates has one website, so run one complete story without restarting the server:

1. Add one driver and five riders from different areas.
2. Set R to 4 km and L to 2 km.
3. Add the driver and two other drivers to the queue.
4. Process the first request.
5. Check the ranking and open the first match.
6. Check the detour calculation by hand.
7. Filter the results by detour.
8. Run the same driver with all six variants and check that the matches are the same.
9. Set R to 0, search again and see the no match message.
10. Undo the change to R, delete a rider, then undo the delete.

Take a screenshot at steps 1, 3, 5, 7 and 9. The course asks for screenshots of the running application.

## 7. Frontend Responsiveness Testing

Press F12 in Chrome, then use the phone and tablet button. Also try one real phone in Phase 8, when the website is online.

| Screen | Laptop | Tablet | Phone, upright | Phone, sideways |
| --- | --- | --- | --- | --- |
| Students |  |  |  |  |
| Add / Edit Student |  |  |  |  |
| Ride Requests |  |  |  |  |
| Find a Match |  |  |  |  |
| Match Results |  |  |  |  |
| Match Details |  |  |  |  |
| Benchmark |  |  |  |  |

For each one, check that:

- nothing overlaps or is cut off,
- the menu opens and closes,
- buttons are easy to tap,
- the map can be moved without trapping the page scroll,
- the OpenStreetMap credit is still visible.

## 8. Security Testing

There is no login, so the login, password and role tests in the example do not apply. Test these instead:

| Test | Expected | Actual | Result |
| --- | --- | --- | --- |
| S1 Name: `<script>alert(1)</script>` | Shown as plain text, nothing runs | Shown as plain text in the list | Pass |
| S2 Search: `' OR 1=1 --` | “Not found”, and all students are still there | Student not found, nothing changed | Pass |
| S3 Open `/main.py` and `/.env` in the browser | 404 for both | 404 for both | Pass |
| S4 Cause an error with a wrong value | Clear message, no Python code or file path shown |  |  |
| S5 Look at the repository on GitHub | No password, database file, real student data or `.venv` |  |  |
| S6 Open an address that does not exist, on the online website | A plain 404 page, not the Flask debugger |  |  |
| S7 Two browser windows add and undo at the same time | No crash, and the list still matches the database |  |  |

**Remaining risk.** Even when all these tests pass, anyone with the link can read, change and delete every record. That is accepted for a course demonstration with made-up students. It is not safe for real students. Real use would need login, permissions, privacy controls and more security work. Write this in the report.

## 9. API & Integration Testing

Test every address in the Phase 6 table with one correct and one wrong request. AI can write these tests with Flask’s test client.

| Request | Expected status | Actual | Result |
| --- | --- | --- | --- |
| Add a correct student | 200 or 201 |  |  |
| Add with a missing name | 400 |  |  |
| Read a student who does not exist | 404 |  |  |
| Add the same registration number again | 409 |  |  |
| Request a match for a full car | 409 |  |  |
| Process an empty queue | 409 |  |  |
| Undo with an empty history | 409 |  |  |
| A search with no matches | 200 and an empty list |  |  |

Also check these:

- Pressing a button twice quickly does not add the same thing twice.
- Stop the server and press a button. The page shows the “server not responding” message.
- Turn off the internet. The map picture may be missing, but the list and calculations still work on your laptop.

## 10. Performance Testing: the Benchmark

The proposal promises a benchmark of all six variants on 50, 200 and 500 students, recording running time and vertices visited.

### Run it fairly

1. Use your laptop, plugged in, with other programs closed. Do not run it on the free host.
2. Use the real Lahore map. Create made-up students at random junctions, with a fixed random seed.
3. Use the same drivers, students, R and L for every variant. For example: 10 drivers, R = 4 km, L = 2 km.
4. Run each case at least three times and keep the middle time (the median). Use `time.perf_counter()`.
5. Do not count loading the map. Record the one-time reverse Dijkstra and the grid building separately, not inside the time per driver. Variants B to D need the first one, and only D needs the grid.
6. Count a vertex only when it is settled, not when an old heap entry is skipped.
7. Check that all variants still give the same matches as A. A fast wrong answer does not count.
8. Save the results to `backend/data/benchmark.csv`, with one row per variant and size. The Benchmark page shows this file.

| Column | Meaning |
| --- | --- |
| variant, students, drivers | What was run. `students` is the number of riders checked for each driver |
| radius_m, detour_m, seed, runs | The settings, so that the run can be repeated |
| median_ms | Median time per driver |
| visited | Average settled junctions per driver |
| matches | Total matches for all drivers |
| same_as_a | Yes or No |
| setup_ms | One-time reverse Dijkstra, plus the grid for D |

Variant A runs one Dijkstra for the driver and one for every student, so it can take several minutes with 500 students. Start with one driver to see how long it needs. If 10 drivers take too long, use fewer drivers for **all** variants and write the number in the report. Never estimate a missing time.

AI may write the benchmark script, because it only measures your functions.

### Result table

Average per driver, measured on 26 December 2026. Charts and explanations: [benchmark results](../benchmark-results.md).

| Variant | Time 50 (ms) | Time 200 (ms) | Time 500 (ms) | Visited 50 | Visited 200 | Visited 500 |
| --- | --- | --- | --- | --- | --- | --- |
| A | 4,373.70 | 17,368.83 | 40,408.50 | 386,022 | 1,491,156 | 3,716,459 |
| B | 78.76 | 77.14 | 76.65 | 7,569 | 7,569 | 7,569 |
| C0 | 91.84 | 76.85 | 82.42 | 7,569 | 7,569 | 7,569 |
| C1 | 2.78 | 2.04 | 2.16 | 249 | 249 | 249 |
| C2 | 1.59 | 1.00 | 1.97 | 143 | 143 | 143 |
| D | 2.20 | 1.41 | 2.36 | 143 | 143 | 143 |

Make two charts for the report with Matplotlib, as the proposal says: time against students, and visited vertices against students. Under each chart, write two or three sentences about what it shows. Install Matplotlib on the laptop only:

```
.venv\Scripts\python -m pip install matplotlib
```

### Questions to answer in the report

- Why does the number of vertices visited by A grow with the number of students, while B, C1 and C2 stay almost the same?
- Why does C0 save little searching compared with B, and when does it help?
- What happens to C1, C2 and D when R becomes larger?
- When does D stop earlier than C2, and why does that become rarer with more students?

Report the numbers you measure, even if they are not what you expected. Then explain them.

## 11. Complexity Analysis

The course requires the time and space complexity of the implemented algorithms. Fill in this table yourself and give one reason for each answer. You will be asked about it.

| Part | Time | Extra space | Reason |
| --- | --- | --- | --- |
| Linked list: add at head, find |  |  |  |
| Stack: push, pop |  |  |  |
| Circular queue: enqueue, dequeue |  |  |  |
| Hash table: average and worst lookup |  |  |  |
| Min-heap: push, pop smallest |  |  |  |
| Graph: storage |  |  |  |
| BFS |  |  |  |
| Dijkstra |  |  |  |
| Merge sort |  |  |  |
| Binary search |  |  |  |
| Haversine filter on n students |  |  |  |
| Variant A for one driver |  |  |  |
| Variant B for one driver |  |  |  |

For C1, C2 and D, explain why the worst case is the same as a full Dijkstra, but the real work is usually much smaller.

## 12. Issue Reporting & Fixing

Write down every problem before you fix it.

| No. | Title and screen | Steps to repeat it | Expected | Actual | Priority | Fix | Retest |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 |  |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |  |

Priorities:

- **Critical:** wrong matches, a variant that disagrees with A, lost data, or the website does not start.
- **High:** a main step does not work, such as adding a student or finding a match.
- **Medium:** something is wrong, but there is another way to do it.
- **Low:** a small visual problem.

Fix Critical first, then High. With the deadline on Sunday, list Medium and Low issues as known problems if there is no time.

### Using AI to fix issues

For pages, NiceGUI and MySQL, AI may fix the code. For `core/`, `algorithms/` and `matching/`, use this prompt and make the change yourself:

```text
This test fails: [paste the test and the error]
My file is [path]. I must fix it myself for my course.
- Explain in simple words what the error means.
- Help me find the wrong line by asking questions or suggesting values to print.
- Do not give me the corrected code.
- Do not change the test.
```

## 13. Regression Testing

After every fix:

1. Run the test that failed.
2. Run all automatic tests once before you commit.
3. Repeat the hand tests for the screen you changed.
4. If you changed anything in `core/`, `algorithms/` or `matching/`, repeat the variant comparison and the benchmark. The old numbers are no longer valid.
5. Commit with a clear message, for example `git commit -m "Fix one-way roads in reversed graph"`.

An issue is not solved because the error message disappeared. Check the complete workflow again.

## 14. Final Testing & Submission

This phase will be considered complete when:

- [ ] All automatic tests pass, including the course rules test.
- [ ] Every variant gives the expected answer for D1 to D19.
- [ ] Every variant matches A on every test case, and A matches the independent answer.
- [ ] R = 0, a full car, an unreachable home and invalid input all behave correctly.
- [ ] The end-to-end story works without restarting the server.
- [ ] Find a Match and Match Results work at phone width.
- [ ] The benchmark table and both charts are ready.
- [ ] The complexity table is complete, and you can explain every row.
- [ ] All Critical and High issues are fixed and retested.
- [ ] The browser console and the server terminal show no errors.
- [ ] Known problems are written in `backend/README.md`.

### Final deliverables

1. Test tables with actual results.
2. The output of the automatic tests, as a screenshot or text.
3. The seed, the number of random cases compared with A and with the independent answer, and the result.
4. Benchmark table, CSV file and two charts.
5. Complexity table.
6. Issue list, with fixed and pending issues.
7. Screenshots of the running application.
8. A list of known limits, such as no login and one shared queue.

Save them in `docs/testing/` and `docs/screenshots/`, so that they are ready for the final report.

### Important Instructions

- Test with wrong values as well as correct ones.
- Do not assume a feature works because its button is visible.
- Never change a test only to make it pass. Change it only when the expected answer itself was wrong.
- Never invent a result or a benchmark number. Write “not tested” if you did not test it.
- Keep a copy of the database file before large tests.

The goal of this phase is to prove that RouteMates gives correct matches, and to have the evidence ready for the evaluation.
