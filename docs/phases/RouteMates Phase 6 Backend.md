# RouteMates Phase 6: Backend

Dec 25, 2026 · @Luqman Butt

## 1. Objective

Build the RouteMates backend: six data structures, five algorithms and six matching variants written by hand in Python, with Flask and SQLite around them.

**This phase holds the graded work.** The course guidelines say students must implement core DSA concepts themselves and be able to explain their code. The SaaS example recommends AI for the whole backend, so RouteMates divides the work differently:

| Part | Who writes it | What AI may do |
| --- | --- | --- |
| Data structures, algorithms, matching variants | You | Explain ideas, ask you questions, review your code, write tests |
| Flask, SQLite, CSV loading | You or AI | Write code that you then read and understand |

Technology: Python 3.12, Flask and SQLite. No MERN stack, because the course requires Python.

## 2. Development Approach

Build from the bottom up. Each step uses only parts that are already tested.

1. Data structures
2. Algorithms
3. Matching variants
4. SQLite storage and CSV loading
5. Flask addresses
6. Connection to the frontend

For every data structure and algorithm, follow this process:

1. Work through a small example on paper.
2. Write down the steps in plain words.
3. Write the Python code yourself.
4. Run its tests and fix what fails.
5. Ask the AI to review it with the prompt in section 7.
6. Explain the code and its time complexity aloud without looking.
7. Commit, for example `git commit -m "Add min-heap"`, and push.

If you cannot do step 6, do not move on yet. That is the question you will get in the evaluation.

## 3. Project Structure and Rules

```
backend/
├── README.md
├── requirements.txt
├── app.py              (starts Flask, serves frontend/)
├── config.py           (file paths, UET location, default R and L)
├── core/               (six data structures)
├── algorithms/         (Dijkstra, BFS, haversine, merge sort, binary search)
├── matching/           (detour formula, grid index, variants A to D)
├── services/           (students, undo, request queue, results)
├── storage/            (SQLite and CSV loading)
├── routes/             (Flask addresses)
├── data/               (CSV files and the database)
├── scripts/            (map export from Phase 5)
└── tests/
```

The earlier `routemates-starter.zip` already has empty functions with names and short descriptions for `core/`, `algorithms/`, `matching/` and `storage/`. Copy those folders into `backend/`, with `tests/test_course_rules.py` and `pytest.ini`, and fill them in. The functions contain no solutions. You will need to add the optional radius, pruning and early stop to the Dijkstra function yourself.

### Rules for core/, algorithms/ and matching/

- Do not use dict, set, heapq, deque, bisect, `sorted()` or `.sort()`. Do not use a graph library.
- A Python list may be used as a plain array, for example inside the heap or as the buckets of the hash table.
- Write your own hash function. Do not use Python’s `hash()`.
- No Flask, SQLite or file reading in these folders.
- Every function has a short comment with its time complexity.

`test_course_rules.py` fails if most of these banned shortcuts appear. It does not check for `hash()`, so watch that one yourself.

Dicts are fine in `routes/` and `storage/`, because Flask needs them for JSON.

## 4. Backend Modules and Development Sequence

### Set 01 – Data Structures

Objective: Build the six structures by hand, in this order.

| Module | Required functionality | Check before moving on |
| --- | --- | --- |
| 1. Linked list | Add at the head, find, remove, go through all values | Remove the first, middle, last and only node |
| 2. Stack | Push, pop, peek, is empty | Pop on an empty stack gives a clear error |
| 3. Circular queue | Enqueue, dequeue, is empty, grow when full | Values stay in order after wrapping around and after growing |
| 4. Hash table | Put, get, remove, list all, own hash function, chaining, resize | Two keys in one bucket both work; adding a key again replaces its value |
| 5. Min-heap | Push, pop smallest, is empty | 1,000 random values come out in order |
| 6. Graph | Add road, list a junction’s roads, make the reversed graph | A one-way road appears in one direction only, and is turned around in the reversed graph |

The stack and queue are the suggested share for Fareena. She must also be able to explain them.

### Set 02 – Algorithms

Objective: Build the searches and sorts on top of your own structures.

| Module | Required functionality | Uses |
| --- | --- | --- |
| 1. BFS | Mark every junction that can reach UET, by searching the reversed graph from UET | Queue, graph |
| 2. Dijkstra | Distances from one junction, the previous junction for each, and the number of junctions visited | Min-heap, graph |
| 3. Bounded Dijkstra | The same search, with optional radius, detour pruning and early stop | Min-heap, graph |
| 4. Path building | Follow the previous junctions back to get the route for the map | Result of Dijkstra |
| 5. Haversine | Straight-line distance between two junctions | None |
| 6. Merge sort | Stable sort by a key | None |
| 7. Binary search | Count how many sorted matches are within a chosen detour | Sorted matches |

Reverse Dijkstra is not a new algorithm. Run the same function on the reversed graph, starting at UET.

### Set 03 – Matching Variants

Objective: Find the same passengers in six ways, each doing less work.

A passenger p is a match for driver d when both are true:

- dist(d, p) is at most R, measured by road.
- dist(d, p) + dist(p, UET) − dist(d, UET) is at most L.

| Variant | What to build |
| --- | --- |
| A | A full Dijkstra from the driver and from every passenger, then check every passenger |
| B | Reverse Dijkstra from UET once at the start. For each driver, one full Dijkstra |
| C0 | B, but first drop passengers whose straight-line distance is above R |
| C1 | B, but stop when the smallest distance taken from the heap is above R |
| C2 | C1, but do not continue through junction x when dist(d, x) + dist(x, UET) − dist(d, UET) is above L |
| D | C2, but use the grid to list nearby passengers first, and stop once all their junctions are settled |

Build A and B first and compare them. Then add the others one at a time.

**Six details that make the variants disagree if you miss them:**

1. **Whole metres.** Round each road length up to a whole metre when loading the CSV. Decimal sums can differ slightly between variants when a detour is exactly L.
2. **Same points.** Measure the straight-line distance between the junctions, not between the exact homes. Drop a passenger only when it is above R + 10 metres, to allow for rounding in the map data.
3. **Same order.** Sort by detour, then pickup distance, then registration number. Without the last one, two equal matches can appear in a different order.
4. **Unreachable homes.** Leave out passengers who can’t reach UET. If the driver can’t reach UET, stop with a clear message.
5. **Old heap entries.** When a junction is taken from the heap a second time, skip it and do not count it as visited.
6. **Whole circle.** In variant D, check every grid cell that touches the circle of radius R + 10 metres, not only the nearest cells.

These rules were checked with a separate test program on 450 random cases. All six variants gave the same matches every time.

### Set 04 – Storage and Services

Objective: Keep student records safe and connect the structures to real actions.

| Module | Required functionality |
| --- | --- |
| 1. Map loader | Read nodes.csv, edges.csv and areas.csv. Give each junction a number from 0, using your hash table to look up its id. Build the graph and the reversed graph |
| 2. Student storage | Save, update, delete and load students in SQLite, with the registration number as the unique key |
| 3. Student service | Load all students into your hash table at the start. Searches use the hash table, not SQL |
| 4. Undo service | Push the opposite of each change to the stack. Undo works for add, edit and delete, and for R and L |
| 5. Request service | Put requests in the queue and process the one at the front |
| 6. Result service | Keep processed results so that the results page can open them again |

When the server starts, run these once: load the map, run BFS, run reverse Dijkstra from UET, load the students, and build the grid.

Important implementation notes:

- Save to SQLite first, then change the hash table, so that both stay the same if saving fails.
- Update the grid when a student is added, moved or deleted.
- The queue and undo history live in memory, so they are empty after a restart. Students are not lost.
- There is no login, so all visitors share the same students, limits, queue and undo history. Mention this in the report as a known limit.

## 5. Backend Functional Requirements

### A. API development

Build the same addresses that `js/api.js` uses in Phase 4. If you change one, change both sides.

| Method and address | What the backend does |
| --- | --- |
| GET /api/summary | Counts students, drivers, riders and waiting requests |
| GET /api/students | Lists students, with an optional role |
| GET /api/students/{reg\_no} | Hash table lookup |
| POST /api/students | Validates, saves and adds an undo step |
| PUT /api/students/{reg\_no} | Updates and adds an undo step |
| DELETE /api/students/{reg\_no} | Deletes and adds an undo step |
| GET /api/undo | Names the change at the top of the stack |
| POST /api/undo | Pops the stack and reverses the change |
| GET /api/areas | Lists area names that match the typed text |
| GET /api/junctions/nearest | Finds the closest junction with haversine and a linear scan |
| GET or PUT /api/limits | Reads or changes R and L; a change adds an undo step |
| GET /api/requests | Lists waiting requests in queue order |
| POST /api/requests | Adds a request to the queue |
| POST /api/requests/next | Takes the front request and runs its variant |
| GET /api/results/{id} | Returns the ranked matches, with an optional highest detour |
| GET /api/map | Returns junctions and roads for drawing |
| GET /api/benchmark | Returns the saved benchmark results |

- Return JSON in the shape from Phase 4, with distances in km. Convert from metres only in `routes/`.
- The detour filter must use your binary search.
- `app.py` serves the files in `frontend/`, so one server runs the whole website.
- The example asks for Swagger. For 17 addresses, a table like this one in `backend/README.md` is enough.

### B. Database

One table is enough: students, with registration number (unique), name, junction number from the map file, area, role and seats. Use `?` placeholders in every SQL statement, never text joined together.

### C. Validation and errors

- Check every value again in the backend, even if the browser already did.
- Registration number, name, home and role are required.
- Role is driver or rider. Seats are whole numbers from 0, for drivers only.
- R and L are numbers of 0 or more.
- Never show a Python error page to the visitor.

| Problem | Status | Code for the frontend |
| --- | --- | --- |
| Missing or wrong value | 400 | invalid\_value |
| Student or result not found | 404 | not\_found |
| Registration number already exists | 409 | duplicate |
| Driver has 0 free seats | 409 | car\_full |
| Driver can’t reach UET | 409 | unreachable |
| Queue or undo history is empty | 409 | nothing\_to\_do |
| Unexpected problem | 500 | server\_error |

Finding no match is not an error. Return an empty list with status 200.

## 6. Backend Testing Requirements

### Your small test map

Draw this map on paper, solve it by hand, then use it in your tests. It is the sample case from Phases 3 and 4. All lengths are in metres.

| From | To | Length | Direction |
| --- | --- | --- | --- |
| 0 (Ali, driver) | 4 (UET) | 14000 | Two-way |
| 0 | 1 (Sara) | 2000 | Two-way |
| 1 | 4 | 12800 | Two-way |
| 0 | 2 (Hamza) | 3100 | Two-way |
| 2 | 4 | 12100 | Two-way |
| 0 | 3 (Ayesha) | 1500 | Two-way |
| 3 | 4 | 14400 | Two-way |
| 0 | 5 (Bilal) | 3500 | Two-way |
| 5 | 4 | 13400 | Two-way |
| 0 | 6 | 1000 | One-way |

Correct answers with R = 4000 and L = 2000:

- BFS: every junction can reach UET except 6.
- Sara: detour 800. Hamza: detour 1200. Ayesha: detour 1900.
- Bilal: detour 2900, so he is not a match.
- Ranked order: Sara, Hamza, Ayesha.
- Showing only detours up to 1500 leaves Sara and Hamza.

### What to test

- Each data structure when empty, with one item and with many items.
- All six variants on the small map, then on random maps, compared with A.
- R = 0, L = 0, no passengers, a full car and an unreachable home.
- Two passengers at the same junction.
- Each address with correct, missing and wrong values.
- Undo after add, edit, delete and a change to R or L.
- Students are still there after restarting the server.

Run the tests from the main `routemates` folder:

```
.venv\Scripts\python -m pytest backend
```

### Test the complete workflow

Add a driver and three riders, add two requests to the queue, process the first one, open the results, filter by detour, open one match, then undo the last student change.

## 7. Reusable AI Prompts

### Prompt 1: Tutor, before you write core code

```text
I am a student building [name, for example a binary min-heap] by hand in Python for a Data Structures and Algorithms course. I must write the code myself.

Read backend/README.md first.
- Explain the idea in simple words with one small example.
- Ask me what each operation should do, one question at a time.
- Correct me when I am wrong.
- Do not write the code or pseudocode for me, even if I ask.
```

### Prompt 2: Reviewer, after you write core code

```text
Review my file [path]. I wrote it for a Data Structures and Algorithms course.

- Do not rewrite my code or give me the corrected code.
- Tell me which line has a problem, and give me an input that shows it.
- Check these rules: no dict, set, heapq, deque, bisect, sorted(), .sort(), hash() or graph library.
- Check empty input, one item, repeated values and large input.
- Tell me if my stated time complexity is wrong.
- Then ask me three questions that a teacher might ask about this file.
```

### Prompt 3: Tests

```text
Write pytest tests for [path] in backend/tests/. Do not change the file itself.
Use the function names and descriptions in the file.
Include empty, single, repeated and many values.
For matching/, compare every variant with variant A on random small maps.
For each test, add one short comment that says what it checks.
```

### Prompt 4: Builder, for Flask and SQLite only

```text
I am building RouteMates, a carpool matching website for UET Lahore students, with Python 3.12, Flask and SQLite.

Read README.md, backend/README.md, frontend/README.md and frontend/js/api.js first.

Task: [one module, for example the student routes]
Requirements: [paste the matching rows from sections 4 and 5]

IMPORTANT INSTRUCTIONS
1. Do not create, change or replace anything in core/, algorithms/ or matching/. I write those files myself.
2. If a function you need there is missing, tell me. Do not write it and do not work around it.
3. Search students through my hash table, sort with my merge sort and filter with my binary search. Do not use SQL, dict or sorted() for these jobs.
4. Follow the addresses and JSON format in frontend/js/api.js exactly.
5. Validate every value and use the error codes in backend/README.md.
6. Use ? placeholders in SQL.
7. Protect shared data with one lock, because two visitors can send requests at the same time.
8. Do not add login, email, payments or a new library.
9. Work on this one module only.

Before coding, explain your plan. After coding, run the tests, list the changed files and explain the code so that I can explain it to my teacher.
```

### Connect the frontend

1. Copy the address table and error codes into `backend/README.md`.
2. Set `USE_MOCK = false` in `frontend/js/api.js`.
3. Remove the temporary JavaScript detour filter.
4. Start the server from the main folder and open <http://127.0.0.1:5000>:

```
.venv\Scripts\python backend/app.py
```

## 8. Parts of the Example We Are Not Building

| In the SaaS example | Why RouteMates leaves it out |
| --- | --- |
| Login, passwords, roles and permissions | Not in the approved proposal |
| Separate companies (multi-tenant) | There is one university |
| Email, file storage and payments | Not in the approved proposal |
| Redis and background jobs | Your own queue handles requests |
| Sandbox and Production | Your laptop is for testing and PythonAnywhere is the live site |

## 9. If Time Gets Short

Finish in this order, so that something complete can always be demonstrated:

1. All six data structures, BFS, Dijkstra and merge sort.
2. Variants A and B, with the student, request and result addresses.
3. Variants C0, C1, C2 and D.
4. Binary search filter, undo for R and L, road map and home page addresses.

The approved proposal promises everything on this list. If something is missing on Sunday, say so in the report instead of hiding it.

## 10. Submission Requirements

1. Python code for all modules, pushed to GitHub.
2. An updated `backend/README.md` with the folder list, setup steps, address table, error codes and known problems.
3. A table with the time and space complexity of every data structure and algorithm.
4. The test results.
5. A list of anything incomplete.

## 11. Completion Criteria

This phase will be considered complete when:

- [ ] All six data structures and all algorithms are written by you and pass their tests.
- [ ] `test_course_rules.py` passes.
- [ ] All six variants give the same matches as A on the small map and on random maps.
- [ ] The website works with `USE_MOCK = false`.
- [ ] Wrong input shows a clear message, and never a Python error page.
- [ ] Students are still there after a restart.
- [ ] You can explain every file in `core/`, `algorithms/` and `matching/` without notes.
- [ ] Fareena can explain the parts she wrote.
- [ ] Everything is pushed to GitHub.

A working and tested variant B is worth more than six variants that disagree. Build the foundation first, test it, then improve it step by step.
