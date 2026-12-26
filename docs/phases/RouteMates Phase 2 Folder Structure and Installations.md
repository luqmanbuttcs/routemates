# RouteMates Phase 2: Folder Structure and Installations

Dec 25, 2026 · @Luqman Butt

> **First version:** this page describes the version without accounts, up to commit `2d23772`. The present application has three portals and
> bookings. See [the architecture](../architecture-update.md).

> **Updated 26 Dec 2026:** RouteMates now uses NiceGUI, MySQL and Railway. The project folders already exist. Where this page still says
> Flask, HTML/CSS/JavaScript or PythonAnywhere, follow [the architecture update](../architecture-update.md).

> **Changed on 26 Dec 2026:** Luqman decided that an AI assistant writes the DSA code. Where this page says that
> the students write it themselves, that was the earlier plan. See [the DSA guide](../dsa-study-guide.md).

## What this phase covers

### Objective

Install the tools, create the RouteMates folder structure, write the three README files, and push everything to GitHub.

- Install VS Code or Antigravity IDE.
- Install an AI coding extension (optional).
- Install Python and Git, and set up the dependencies.
- Create the folder structure with three README files and a .gitignore.
- Give all three README files to your AI tool.
- Push to the repository and check that the folders are there.

No app code is written in this phase. The commands below are for Windows.

## 1. Install the Tools

Skip anything you already have.

| Tool | Where to get it | Note |
| --- | --- | --- |
| VS Code or Antigravity IDE | [VS Code](https://code.visualstudio.com/) or [Antigravity](https://antigravity.google/download) | One is enough. The course guidelines name VS Code and PyCharm. |
| AI coding extension (optional) | Extensions view of the editor | Use the AI built into Antigravity, or install another one. Some of them need a paid plan. |
| Python 3.12 | [Python 3.12.10](https://www.python.org/downloads/release/python-31210/) | Choose “Windows installer (64-bit)” and tick “Add python.exe to PATH”. Later 3.12 releases have [no Windows installer](https://www.python.org/downloads/release/python-31216/). |
| Git | [Git downloads](https://git-scm.com/downloads) | Keep the default options. |
| GitHub account | [github.com](https://github.com/) | You and Fareena each need one. |

Python 3.12 matches the approved proposal, and PythonAnywhere, the free host suggested for Phase 8, [supports it](https://help.pythonanywhere.com/pages/PythonVersions).

Close and reopen your editor, open Terminal > New Terminal, and check:

```
py -3.12 --version
git --version
```

Both commands should print a version number.

## 2. Folder Structure

Create a folder named `routemates` and set up this structure inside it:

```
routemates/
│
├── frontend/
│   └── README.md
│
├── backend/
│   ├── README.md
│   └── requirements.txt
│
├── README.md
│
└── .gitignore
```

- **frontend/** holds everything the browser shows: pages, styling, JavaScript and the map.
- **backend/** holds the Python code: your data structures, algorithms, matching variants, database and the Flask server.
- **requirements.txt** lists the Python packages to install.

The two folders are separate, but they run as one website. Flask serves the files in `frontend/`, so one free host is enough.

### Where the later files come from

`docs/starter/backend/` holds empty outlines for the data structures, algorithms, matching variants and student storage, and the test for the course rules. Do not copy them now. Phase 6 tells you when.

| Files | Go into | Phase |
| --- | --- | --- |
| Pages, styling, JavaScript | frontend/ | 4 |
| Map export script and CSV files | backend/scripts/, backend/data/ | 5 |
| The outlines from docs/starter/backend/ | backend/ | 6 |
| app.py, config.py, services/, routes/ | backend/ | 6 |
| Benchmark script | backend/benchmark/ | 7 |
| Diagrams, screenshots, test results | docs/ | When you have them |

An older `routemates-starter.zip` used a different folder layout. Do not use it.

## 3. Write the Three README Files

The main README.md already exists in the repository with the text below. When you create the two folders, remove its line “Planned, not in the repository yet”. Keep registration numbers out of all three files, because the repository is public. Create the other two and copy each block into its file. The AI tool reads these files to understand the project, so keep them up to date.

### README.md (main folder)

```text
# RouteMates

RouteMates is a planned website that will help UET Lahore students find carpool partners
whose road route to campus fits their own. It will rank passengers by detour: the
extra road distance a driver covers to pick someone up.

It will suggest candidates only. It will not check travel times, book seats or
contact anyone.

## Status

Planning and documentation stage. This repository holds the phase documents.
There is no working application code, no website and no test or benchmark result
yet. The files in docs/starter/ are empty outlines that raise NotImplementedError.
Everything below describes the plan. Update this section after each phase.

## Project

DSA final lab project (CSC-200L), UET Lahore

- Muhammad Luqman Butt
- Fareena Zafar

## How it will work

1. The roads around UET are loaded as a weighted graph.
2. Reverse Dijkstra runs once from UET and gives every junction's distance to campus.
3. A driver sets a search radius (R) and a detour limit (L), then asks for a match.
4. The request joins a queue, and the matching engine finds passengers within R and L.
5. Merge sort ranks them by detour, and the website shows the list and the route on a map.

The main formula:

    detour(d, p) = dist(d, p) + dist(p, UET) - dist(d, UET)

A passenger p matches driver d when dist(d, p) <= R and detour(d, p) <= L.
Ranking: smallest detour, then smallest pickup distance, then registration number.

## Folders

- docs/phases/ : the plan and instructions for each phase
- docs/starter/ : empty outlines of the DSA files, to be written by the students in Phase 6

Planned, not in the repository yet:

- frontend/ : pages, styling, JavaScript and the map
- backend/ : data structures, algorithms, matching, database, Flask

## Planned tools

- Backend: Python 3.12, NiceGUI, MySQL
- Frontend: HTML, CSS, JavaScript, Leaflet with OpenStreetMap
- Tests: pytest

## Phases

1. [Research and product understanding](docs/phases/RouteMates%20Phase%201%20Research%20and%20Product%20Understanding.md)
2. [Folder structure and installations](docs/phases/RouteMates%20Phase%202%20Folder%20Structure%20and%20Installations.md)
3. [UI/UX design](docs/phases/RouteMates%20Phase%203%20UI%20UX%20Design.md)
4. [Frontend](docs/phases/RouteMates%20Phase%204%20Frontend.md)
5. [External platforms](docs/phases/RouteMates%20Phase%205%20External%20Platforms.md)
6. [Backend](docs/phases/RouteMates%20Phase%206%20Backend.md)
7. [Testing and fixing](docs/phases/RouteMates%20Phase%207%20Testing%20and%20Fixing.md)
8. [Deployment](docs/phases/RouteMates%20Phase%208%20Deployment.md)

## Rules for everyone, including AI tools

- The six data structures and all algorithms are written by the students.
  AI tools may explain, review and test them, but must not write them.
- Do not use dict, set, heapq, deque, bisect, sorted(), .sort() or hash() in the core logic.
- Payments, chat, live tracking and AI features are out of scope.
- Work only on the current phase.
- Never commit passwords, keys or real students' data.

## Known limits of the design

- There is no login, so every visitor can read and change all records.
  Use made-up students only. Real use would first need login, permissions and
  privacy controls.
```

### frontend/README.md

```text
# RouteMates frontend

Everything the browser shows. Plain HTML, CSS and JavaScript, with no build step.
Flask serves this folder, so the website and the backend run together.

## Screens (draft, to be settled in Phase 3)

1. Students: add, edit, delete and search students, and undo the last change.
   Fields: registration number, home location, driver or rider, seats.
2. Find a match: choose a driver, radius R, detour limit L and a variant (A, B, C0, C1, C2, D).
3. Results: ranked passengers with the extra distance for each, and the route on a map.
4. Benchmark: running time and visited vertices for all six variants.

## Map

Leaflet draws OpenStreetMap tiles, the pins and the route line.
Leaflet only draws. The route comes from our own Dijkstra in the backend.
Keep the OpenStreetMap credit visible on the map.

## Rules

- Do not calculate distances, detours or rankings here. Ask the backend.
- Do not sort or filter matches in JavaScript. The backend does this with
  merge sort and binary search.
- Every screen must work on a phone.
- Show a clear message for invalid input, no match found and server errors.
```

### backend/README.md

```text
# RouteMates backend

Python 3.12. Holds the data structures, algorithms, matching variants, database
and the Flask server.

## Planned folders (added in later phases)

- core/       : the six data structures
- algorithms/ : Dijkstra, BFS, haversine, merge sort, binary search
- matching/   : detour formula and variants A to D
- services/   : students, undo, request queue, results
- storage/    : save and load students in MySQL, load the map CSV files
- routes/     : Flask addresses
- data/       : UET road map as CSV files
- scripts/    : one-time map export with OSMnx
- tests/      : test cases
- benchmark/  : timing of the six variants
- app.py      : Flask server

## Data structures (written by hand)

- Graph (adjacency list) : junctions and roads, plus a reversed copy
- Singly linked list     : each junction's roads, and each hash bucket's chain
- Binary min-heap        : priority queue for Dijkstra
- Hash table (chaining)  : student lookup, location lookup, grid index in variant D
- Queue (circular array) : ride requests, first come, first served
- Stack                  : undo

## Algorithms (written by hand)

- Dijkstra and reverse Dijkstra : shortest road distances
- BFS           : flags homes that can't reach UET
- Haversine     : straight-line distance filter
- Merge sort    : ranks matches by detour, then pickup distance, then registration number
- Binary search : keeps matches under a chosen detour

## Matching variants

- A  : brute force, used as the correct answer
- B  : one reverse Dijkstra from UET, plus one Dijkstra per driver
- C0 : B with a haversine filter first
- C1 : Dijkstra that stops at radius R
- C2 : C1 that also skips roads which break the detour limit L
- D  : C2 with a grid index

Every variant must return the same matches as A.

## Rules

- core/, algorithms/ and matching/ must not use dict, set, heapq, deque, bisect,
  sorted(), .sort(), hash() or any graph library.
- Tests may use a graph library to check the answers independently.
- NiceGUI and MySQL code stays out of those three folders.
- OSMnx only exports the map once. It is never used for routing.
- Handle invalid input, homes that can't reach UET, R = 0, full cars and no matches.

## Set up (run from the main routemates folder)

    py -3.12 -m venv .venv
    .venv\Scripts\python -m pip install -r backend/requirements.txt
```

## 4. Set Up the Dependencies

Put this in `backend/requirements.txt`:

```
Flask==3.1.3
pytest==9.2.0
```

Put this in `.gitignore` in the main folder:

```
.venv/
__pycache__/
.pytest_cache/
*.db
*.db-journal
*.csv.new
*.csv.old
.env
cache/
.vscode/
.idea/
```

Open the `routemates` folder in your editor and run these one at a time in the terminal:

```
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r backend/requirements.txt
.venv\Scripts\python -m flask --version
```

The last command should show Python 3.12 and Flask 3.1.3. MySQL Server is installed separately. Leaflet and OSMnx are added in later phases. `cache/` is where OSMnx keeps its downloads.

## 5. Give the README Files to Your AI Tool

Open the `routemates` folder in your editor, open your AI coding tool and paste this:

```text
Read README.md, frontend/README.md and backend/README.md.
Do not write or change any files yet.
Tell me in simple words:
1. What RouteMates does and who uses it.
2. What belongs in frontend/ and what belongs in backend/.
3. Which parts I must write myself, and why.
4. Anything in the three files that is unclear or contradictory.
```

If an answer is wrong, fix the README file, then ask again.

You can write everything manually, or use an AI tool for faster development. The course sets one limit: students must implement the core DSA concepts themselves and be able to explain their code. So split the work like this:

| AI can help build | You write yourself |
| --- | --- |
| Folder setup and README files | The six data structures |
| Pages, styling and map display | Dijkstra, BFS, haversine, merge sort, binary search |
| NiceGUI pages and MySQL storage | Detour formula and the six matching variants |
| Explaining, reviewing and testing your code | The complexity analysis you will present |

## 6. Push to GitHub and Check

1. The repository already exists at [github.com/luqmanbuttcs/routemates](https://github.com/luqmanbuttcs/routemates), and your local folder is connected to it. Do not create another one and do not run `git init` again. Do not write your registration numbers in any file here if the repository is public. They belong on the cover page of the report, which you hand in directly.
2. If this is your first time using Git on this laptop, set your name and the email of your GitHub account:

```
git config --global user.name "Your Name"
git config --global user.email "your-github-email"
```

3. In the `routemates` folder, run these one at a time:

```
git add .
git status
git commit -m "Set up folder structure and README files"
git push
```

`git status` should list exactly four new files and the changed main README, if the phase documents and the main README are already pushed. If `.venv` appears, check the `.gitignore` file before you commit. The first push may open a browser window to sign in to GitHub.

4. Refresh the repository page. You should see `docs`, `frontend`, `backend`, `README.md` and `.gitignore`. Open both folders and check that their README files show the content.
5. In the repository, open Settings > Collaborators and invite Fareena.

Git does not save empty folders. The README inside each folder is what makes it appear on GitHub.

## 7. Completion Criteria

This phase will be considered complete when:

- [ ] The editor, AI tool, Python 3.12 and Git are installed.
- [ ] The folder structure matches section 2.
- [ ] All three README files have their content.
- [ ] Flask is installed in `.venv` and its version prints.
- [ ] The AI tool has read the README files and explained the project correctly.
- [ ] The repository on GitHub shows both folders, the README files and .gitignore.
- [ ] `.venv` is not on GitHub.
- [ ] Fareena has accepted the invite and can open the repository.

## Important Instructions

- Do not write app code during this phase.
- Do not upload `.venv`, passwords, keys or real students’ data.
- Read the README files yourself before giving them to the AI tool.
- Do not let an AI tool write the data structures or algorithms.
- Commit after each finished step, with a message that says what changed.

The goal of this phase is a clean project on GitHub that you, Fareena and your AI tool all understand in the same way.
