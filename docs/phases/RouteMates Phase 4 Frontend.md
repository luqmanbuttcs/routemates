# RouteMates Phase 4: Frontend

Dec 25, 2026 · @Luqman Butt

> **First version:** this page describes the version without accounts, up to commit `2d23772`. The present application has three portals and
> bookings. See [the architecture](../architecture-update.md). The data structures, variants and hand-calculated cases here are still valid.

> **Updated 26 Dec 2026:** RouteMates now uses NiceGUI, MySQL and Railway. The nine screens are built in `ui/`, so there is no `frontend/` folder; the screen requirements here still apply. Where this page still says
> Flask, HTML/CSS/JavaScript or PythonAnywhere, follow [the architecture update](../architecture-update.md).

## What this phase covers

### Objective

Convert the 10 Stitch screens into a working frontend for RouteMates, using sample data until the backend is ready in Phase 6.

The result does not need to be pixel-perfect. It must be functional, easy to understand and easy to connect to your Python code. You may use any AI coding assistant for this whole phase, because it contains no data structures or algorithms.

### Development approach

1. Set up the shared files first: layout, styles, sample data and the API file (section 3).
2. Open one Stitch screenshot from `docs/design/`.
3. Give it to your AI tool with the prompt in section 4.
4. Test the buttons, form, navigation and messages yourself.
5. Fix obvious errors, commit, and move to the next screen.
6. Repeat for all screens in the build order in section 2.
7. Update `frontend/README.md` at the end.

The Stitch images are references, not strict requirements. You can simplify a layout, adjust spacing or use a different component.

## 1. General Functional Requirements for Every Screen

### Navigation and layout

- Use the same top navigation bar on every page: Home, Students, Requests, Find a Match, Benchmark, Road Map.
- Highlight the current page.
- Give every page a title, a one-line description and one main button.
- On a phone, collapse the navigation into a menu button.

### Forms and buttons

- Every visible button must do something meaningful.
- Validate required fields and show the error beside the field.
- Show a success or error message after each action.
- Provide Save and Cancel on forms.
- Ask for confirmation before deleting.
- Use dropdowns for fixed choices, such as role and variant.
- Disable a button while its request is running, so that one click is not sent twice.
- Show a loading state while a page waits for the backend, and an error message with a Try Again button if it fails.

### Tables and records

- Search and filters must change what is shown.
- Add pagination when a list has more than 25 rows.
- Show an empty state when there are no records.

### Data and backend

- Keep every backend call in one file, `js/api.js`.
- Keep all sample data in one file, `js/mock-data.js`. Never repeat it inside pages.
- Do not calculate distances, detours or rankings in JavaScript. Show what the backend returns, in the order it returns it.
- Show student names and other typed text as plain text, never as HTML.

### Access control

The proposal has no login, so every visitor sees the same pages and can change the data. Use only made-up students. The backend must still check every value it receives, because browser checks can be skipped.

### Responsive design

- Build for desktop first, then check at phone width.
- Find a Match and Match Results must work well on a phone.
- Wide tables may scroll sideways.

## 2. Screen-by-Screen Functional Requirements

Screen numbers match Phase 3. **Build in this order: 2, 3, 6, 7, 10, then 4, 8, 9, then 1 and 5.** If time runs out, the main workflow still works.

### Set 01 – Foundation, Students & Requests

Objective: Manage students and ride requests, and introduce the project.

| Screen | Functional requirements |
| --- | --- |
| 1. Home | Explain RouteMates in one sentence. Find a Match and Add Student open their pages. Show the number of students, drivers, riders and pending requests. |
| 2. Students | List students with registration number, name, area, role, seats and status. Search by exact registration number, and filter by role. Edit opens the filled form. Delete asks for confirmation. Undo names the last change and reverses it. |
| 3. Add / Edit Student | Collect registration number, name, home location, role and seats. Show seats only for drivers. Choose the home by area name or by clicking the map, and show the nearest junction. Reject a repeated registration number. In edit mode, load the saved values and lock the registration number. |
| 4. Ride Requests | Show waiting requests in the order they arrived, with the first one marked Next. Process Next Request handles only that one and opens its results. Show recently processed requests. |
| 5. Road Map Overview | Show UET and the main roads on a map, with a legend and the counts for the whole graph. Show junction dots only when zoomed in, because the full map can have many thousands. A toggle shows or hides student homes. |

Expected workflow: Home, then Students, then Add Student, then back to Students with the new record visible.

Important implementation notes:

- Keep one shared undo history for students and for R and L. The Undo button always names what it will reverse.
- Disable Undo when the history is empty.
- A rider has no seats. A driver may have 0 seats, which means the car is full.
- Mark a student whose home can’t reach UET, and leave them out of matching.

### Set 02 – Matching, Results & Benchmark

Objective: Find passengers for a driver, explain the result and compare the variants.

| Screen | Functional requirements |
| --- | --- |
| 6. Find a Match | Choose a driver, R, L and a variant. The slider and number field for each limit stay in step. Undo reverses the last change to R or L. Find Matches and Add to Queue work as described below. |
| 7. Match Results | List matches from the smallest detour, beside a map. Selecting a match highlights its route, and selecting a pin highlights its row. “Show only detours up to” updates the list and the map. View Details and Change Limits open their pages. |
| 8. Match Details | Show the direct trip, the trip with pickup, the detour and the calculation behind it. Show the route on the map and the two passed checks. Back returns to the same results. |
| 9. No Match and Error States | Not a separate page. Show these messages inside screens 3, 4, 6 and 7: no match found, home can’t reach UET, car is full, invalid value and server not responding. Each message has a button that helps fix the problem. |
| 10. Benchmark | Choose 50, 200 or 500 students and show the saved results: bars for time and junctions visited, and a table for all six variants. The page does not run the benchmark. That happens on your laptop in Phase 7, because the free host is too slow for it. Export CSV downloads the table. |

Expected workflow: Find a Match, then Match Results, then Match Details.

Important implementation notes:

- **Find Matches** adds the request to the queue. If nobody is waiting, it is processed at once and the results open. Otherwise, open Ride Requests and show its position.
- **Add to Queue** only adds the request, so that you can show several waiting requests in the demonstration. If your Stitch screen does not have this button, add it while building.
- R and L must be numbers of 0 or more. R = 0 and L = 0 are both allowed, and a passenger exactly at a limit is a match.
- A match is a suggestion. Do not use words such as “booked” or “confirmed”.
- Leaving Match Results and coming back must not lose the driver, limits or variant.
- Label the benchmark “Sample data” until Phase 7 provides real results.

## 3. Frontend Development Requirements

### A. Technology and project structure

Use plain HTML, CSS and JavaScript. The example recommends the MERN stack, but the course requires Python, so the backend is Flask. Plain files need no build step, and Flask can serve them directly from `frontend/`.

The only library is [Leaflet](https://leafletjs.com/) 1.9.4 for the map, loaded from its CDN. Leaflet 2.0 is still in beta and is used differently, so tell your AI tool the exact version.

```
frontend/
├── README.md
├── index.html            (screen 1)
├── students.html         (screen 2)
├── student-form.html     (screen 3)
├── requests.html         (screen 4)
├── road-map.html         (screen 5)
├── find-match.html       (screen 6)
├── results.html          (screen 7)
├── match-details.html    (screen 8)
├── benchmark.html        (screen 10)
├── css/
│   └── style.css
└── js/
    ├── api.js            (every backend call)
    ├── mock-data.js      (all sample data)
    ├── layout.js         (navigation bar)
    ├── ui.js             (messages, dialogs, badges, empty states)
    ├── map.js            (all Leaflet code)
    └── pages/            (one file for each page)
```

### B. Reusable components

Build these once and use them on every page:

- Navigation bar.
- Buttons, form fields and dropdowns.
- Data table with search, filter and pagination.
- Status badges.
- Confirmation dialog.
- Success and error messages.
- Loading, empty and error states.
- Map with pins, route line and legend.
- Simple bar chart made with HTML and CSS.

### C. Map

- Put all Leaflet code in `js/map.js`.
- Use the tile address `https://tile.openstreetmap.org/{z}/{x}/{y}.png`, and keep it in one place so that it is easy to change.
- Keep “© OpenStreetMap contributors” visible on the map. The [tile policy](https://operations.osmfoundation.org/policies/tiles/) requires it and forbids bulk downloads.
- The backend sends the route as a list of points. JavaScript only draws the line.
- Every point is `[latitude, longitude]`, which is the order Leaflet expects. Never swap it in JavaScript.
- Create the map with `preferCanvas: true`, so that many road lines stay fast.
- If a route has fewer than two points, for example when the passenger lives at the driver’s junction, show the pins without an error.

### D. Sample data and the API file

Pages call functions in `js/api.js`, and never call the backend directly. One setting in that file, `USE_MOCK = true`, makes the functions return sample data. In Phase 6 you change it to `false`.

Keep changed sample data in the browser’s `sessionStorage`, so that a new student is still there after you open another page.

This is the draft list of backend addresses. Phase 6 will build the same list in Flask.

| Action | Method and address |
| --- | --- |
| Home page counts | GET /api/summary |
| List or filter students | GET /api/students |
| Find one student | GET /api/students/{reg\_no} |
| Add a student | POST /api/students |
| Edit a student | PUT /api/students/{reg\_no} |
| Delete a student | DELETE /api/students/{reg\_no} |
| Name of the last change | GET /api/undo |
| Undo the last change | POST /api/undo |
| Search area names | GET /api/areas |
| Nearest junction to a map point | GET /api/junctions/nearest |
| Read or change R and L | GET or PUT /api/limits |
| List requests | GET /api/requests |
| Add a request to the queue | POST /api/requests |
| Process the next request | POST /api/requests/next |
| Read results, with an optional detour value | GET /api/results/{id} |
| Junctions and roads for the map | GET /api/map |
| Benchmark results | GET /api/benchmark |

Use one result shape everywhere. This example is the sample case from Phase 3:

```json
{
  "id": 1,
  "driver": {"reg_no": "2025-CS-901", "name": "Ali", "seats": 3},
  "radius_km": 4.0,
  "detour_limit_km": 2.0,
  "variant": "D",
  "direct_km": 14.0,
  "matches": [
    {
      "reg_no": "2025-EE-902",
      "name": "Sara",
      "area": "Model Town",
      "to_pickup_km": 2.0,
      "pickup_to_uet_km": 12.8,
      "detour_km": 0.8,
      "route": [[31.47, 74.30], [31.48, 74.32], [31.58, 74.36]]
    }
  ]
}
```

The sample version of the detour filter may use a simple JavaScript filter. Delete it in Phase 6, when your binary search does this work.

### E. Functional expectations

A screen is not complete just because it looks like the Stitch image. For example:

- Add Student opens a working form, and saving it updates the list.
- Edit loads the selected student.
- Delete asks first, and Undo brings the student back.
- Search finds the right student or says that none was found.
- Find Matches opens results for the chosen driver.
- Selecting a match changes the route on the map.
- The detour filter changes both the list and the map.

## 4. How to Use an AI Coding Tool

Do not ask the AI to build all the screens in one request. Work one screen at a time.

### First prompt: shared files

Use this once, before any screen:

```text
Read README.md, frontend/README.md and backend/README.md.
I have attached the Stitch screenshot of the Students screen as the style reference.

Create only the shared frontend files, with no pages yet:
- frontend/css/style.css
- frontend/js/layout.js, ui.js, map.js, api.js and mock-data.js

Use plain HTML, CSS and JavaScript modules. No framework and no build step.
Use Leaflet 1.9.4 from its CDN, with the 1.9.4 syntax, not 2.0.
Put every backend call in api.js, with USE_MOCK = true for now.
Keep changed sample data in sessionStorage.
Use only made-up students.

The backend addresses and the result format are below. Follow them exactly:
[paste the address table and the JSON example from section 3D]
```

### Reusable prompt: one screen

```text
I am building RouteMates, a carpool matching website for UET Lahore students. It is a Data Structures and Algorithms course project.

I have attached a Google Stitch screenshot. Use it as a visual reference and build this screen in my existing frontend.

Screen: [number and name]
File: [for example frontend/students.html and frontend/js/pages/students.js]
Requirements: [paste this screen's row from section 2, with the implementation notes]

IMPORTANT INSTRUCTIONS
1. First read frontend/README.md and the existing files in frontend/.
2. Follow the existing structure and style. Do not add a framework or new library.
3. Reuse the functions in layout.js, ui.js, map.js and api.js.
4. The screenshot is a reference. An exact copy is not required.
5. Make every visible button, form, filter and link work.
6. Validate the form and show clear success and error messages.
7. Call the backend only through api.js. Add sample data only in mock-data.js.
8. Do not calculate distances, detours or rankings in JavaScript.
9. Show typed text with textContent, not innerHTML.
10. The page must work on desktop and at phone width.
11. Do not change anything in backend/, and do not rewrite unrelated files.
12. Do not add login, payments, chat, ratings or live tracking.

Before coding, tell me which files you will create or change.
After coding, check the browser console for errors, list the changed files and explain how I can test the screen.
```

### Test each screen yourself

Run this from the main `routemates` folder, then open <http://localhost:5500>:

```
.venv\Scripts\python -m http.server 5500 --directory frontend
```

Do not open the HTML files by double-clicking them. JavaScript modules and map tiles need a real web address. Press Ctrl+C in the terminal to stop the server.

For each screen:

1. Click every button and link.
2. Submit the form empty, with wrong values and with correct values.
3. Press F12 and check that the Console tab shows no errors.
4. Check the page at phone width.
5. Commit, for example `git commit -m "Add Students screen"`, and push.

## 5. Completion Criteria

This phase will be considered complete when:

- [ ] Screens 2, 3, 6, 7 and 10 work with sample data.
- [ ] Screens 1, 4, 5 and 8 work, or are listed as remaining in `frontend/README.md`.
- [ ] The messages from screen 9 appear in the right places.
- [ ] You can add a student, find matches and see a route without an error.
- [ ] Every backend call is in `js/api.js`, and all sample data is in `js/mock-data.js`.
- [ ] Find a Match and Match Results work at phone width.
- [ ] The browser console shows no errors.
- [ ] `frontend/README.md` is updated and everything is pushed to GitHub.

## Important Instructions

- Do not write data structures, algorithms or Flask code during this phase.
- Do not spend hours on small visual details. The backend is the part that is graded for DSA.
- Read the code the AI writes. You should be able to say what each file does.
- Do not use sample benchmark numbers in the report.
- If a screen is stuck, note the problem, move on and come back later.

A simple screen that works is better than a beautiful screen with buttons that do nothing. Make it exist first, then refine it.

**Final instruction:** Complete the screens, test your work, and update `frontend/README.md` before starting Phase 5. Record the final page list, the shared files, how to run the frontend, and anything still missing.
