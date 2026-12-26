# RouteMates Phase 3: UI/UX Design

Dec 25, 2026 · @Luqman Butt

> **First version:** this page describes the version without accounts, up to commit `2d23772`. The present application has three portals and
> bookings. See [the architecture](../architecture-update.md). The data structures, variants and hand-calculated cases here are still valid.

> **Updated 26 Dec 2026:** RouteMates now uses NiceGUI, MySQL and Railway. The screens and rules here still apply. Where this page still says
> Flask, HTML/CSS/JavaScript or PythonAnywhere, follow [the architecture update](../architecture-update.md).

## What this phase covers

### Objective

Use Google Stitch AI to design every RouteMates screen before any frontend code is written. You will paste two prompts, one after the other, and get 10 screens in one visual style.

The SaaS example has 100 screens for companies, billing and staff. RouteMates needs 10, because that covers every feature in the approved proposal and can still be built by Sunday.

| # | Screen | What works behind it | Build |
| --- | --- | --- | --- |
| 1 | Home | None | If time allows |
| 2 | Students | Hash table search, undo stack | First |
| 3 | Add / Edit Student | Hash table insert, undo stack, BFS check | First |
| 4 | Ride Requests | Circular queue | Second |
| 5 | Road Map Overview | Graph, linked list, BFS | If time allows |
| 6 | Find a Match | Queue, undo stack for R and L | First |
| 7 | Match Results | Dijkstra with min-heap, merge sort, binary search | First |
| 8 | Match Details | Reverse Dijkstra, detour formula | Second |
| 9 | No Match and Error States | R and L limits, BFS check, seat check | Second |
| 10 | Benchmark | All six variants | First |

The proposal has no login, so there are no login or password screens.

## 1. Set Up Google Stitch

1. Open [Google Stitch](https://stitch.google.com/) and sign in with your Google account. It is free, and a [November 2026 review](https://animaapp.com/blog/ai-design-en/google-stitch-review/) says it is for users aged 18 and over.
2. Start a new project and choose a web design, not a mobile app.
3. Paste the Set 01 prompt and wait for all its screens.
4. In the same project, paste the Set 02 prompt.
5. Fix single screens with the short prompts in section 4.

Each set has five screens. The example says Stitch makes 10 screens in one prompt, but a [guide from November 2026](https://freakyjolly.com/google-stitch-guide/) says up to five connected screens. If Stitch stops early, type: “Continue with the remaining screens in the same style.”

Stitch has a monthly limit on generations, and Google does not publish a fixed number. Fix one screen at a time instead of generating the whole set again.

## 2. Stitch AI Prompt – Set 01: Foundation, Students & Requests

```text
Design exactly 5 high-fidelity desktop web application screens for RouteMates, a carpool matching website for students of UET Lahore, Pakistan.

RouteMates helps a student driver find passengers whose road route to campus fits their own. It ranks passengers by detour: the extra road distance the driver covers to pick someone up. Every trip ends at UET Lahore. It is a university Data Structures and Algorithms project, not a commercial product.

Establish a visual design system that will be reused for 5 more screens.

DESIGN SYSTEM
- Style: clean, calm and practical, like a modern map or transit tool.
- Primary color: deep blue. Use it for main buttons, links and the selected route.
- Green: a valid match. Amber: a warning. Red: an error or delete. Gray: a rejected student.
- Never use color alone. Always add a text label or an icon.
- Background: very light cool gray. Cards: white with subtle borders.
- Typography: one modern, highly readable sans-serif font.
- Icons: simple line icons in Lucide style.
- Consistent spacing and rounded corners. No heavy gradients or decorative illustrations.
- Design at desktop width, with a layout that can stack into one column on a phone.

SHARED LAYOUT
- Top navigation bar with the RouteMates name and these links: Home, Students, Requests, Find a Match, Benchmark, Road Map.
- A clear page title, a one-line description and one main action button on each screen.
- Reusable buttons, form fields, tables, cards, status badges, confirmation dialogs and short success or error messages.

SAMPLE DATA
- Use made-up students with registration numbers such as 2025-CS-901, 2025-EE-902 and 2025-ME-903.
- Use Lahore areas such as Johar Town, Model Town, Gulberg, Iqbal Town, Wapda Town and Garden Town.
- Show all distances in kilometres with one decimal place.

SCREENS - GENERATE IN THIS EXACT ORDER

1. Home
- One sentence that explains RouteMates.
- Main button: Find a Match. Second button: Add Student.
- Three steps: add students, set your limits, see ranked passengers.
- A simple picture of a route: driver, passenger pickup, UET.
- A small summary: number of students, drivers, riders and pending requests.

2. Students
- Table: registration number, name, area, role (Driver or Rider), seats, status.
- Status values: Ready, Can't reach UET.
- Search box for an exact registration number.
- Filter by role.
- Add Student button. Edit and Delete actions on each row.
- Undo button that names the last change, for example "Undo: deleted 2025-CS-901".
- Delete confirmation dialog.

3. Add / Edit Student
- Fields: registration number, name, home location, role (Driver or Rider), seats.
- Show the seats field only when the role is Driver.
- Home location: search by area name, or click a point on a map of Lahore.
- Show the nearest road junction that was selected.
- Clear error text beside a field, for example "This registration number already exists".
- Save and Cancel buttons.

4. Ride Requests
- Pending driver requests shown in order, first come, first served.
- Each request: position, registration number, area, radius R, detour limit L, time added.
- The request at the front is marked "Next".
- Main button: Process Next Request.
- A list of recently processed requests with the number of matches found.
- Empty state: "No pending requests".

5. Road Map Overview
- Large map of the roads around UET Lahore, with a clear UET marker.
- Main roads as thin lines. Junctions as small dots, only when zoomed in.
- Side panel: number of junctions, number of roads, and junctions that can't reach UET.
- Toggle to show or hide student homes.
- Legend that explains every marker and line.

IMPORTANT
- Do not add login, passwords, payments, prices, chat, ratings, notifications, live tracking or AI features.
- Do not use the official UET logo or photos of real people.
- Use realistic labels, not placeholder text.
- Do not generate mobile app screens.
- Generate 5 separate complete screens, not one image with small previews.
```

## 3. Stitch AI Prompt – Set 02: Matching, Results & Benchmark

```text
Continue the same RouteMates website. Reuse the design system, top navigation bar, buttons, tables, badges and map style from Set 01 without changing them.

Design exactly 5 separate high-fidelity desktop web application screens for finding matches, reading results and comparing algorithm speed.

USE THIS SAMPLE CASE ON SCREENS 6, 7 AND 8
- Driver: Ali, 2025-CS-901, Wapda Town, 3 seats, 14.0 km from UET by road.
- Search radius R = 4.0 km. Detour limit L = 2.0 km. Variant: D.
- Match 1: Sara, 2025-EE-902. Driver to pickup 2.0 km, pickup to UET 12.8 km, detour 0.8 km.
- Match 2: Hamza, 2025-ME-903. Driver to pickup 3.1 km, pickup to UET 12.1 km, detour 1.2 km.
- Match 3: Ayesha, 2025-CS-904. Driver to pickup 1.5 km, pickup to UET 14.4 km, detour 1.9 km.
- Not a match: Bilal, 2025-CE-905. Detour 2.9 km, over the limit.

SCREENS - GENERATE IN THIS EXACT ORDER

6. Find a Match
- Choose a driver by registration number. Show their area, seats and road distance to UET.
- Search radius R: slider and number field in km, with the helper text "How far you will go to reach a passenger".
- Detour limit L: slider and number field in km, with the helper text "Extra distance you accept for the whole trip".
- Matching variant: A, B, C0, C1, C2 or D, each with a one-line description:
  A: checks everyone, slowest
  B: shares one search from UET
  C0: skips homes too far in a straight line
  C1: stops searching at radius R
  C2: also skips roads over the detour limit
  D: also checks only nearby map cells
- A map preview with the driver's home and UET.
- Undo button for the last change to R or L.
- Main button: Find Matches. Second button: Add to Queue.

7. Match Results
- The most important screen. Ranked list on the left, large map on the right.
- Summary line: driver, R, L, variant and number of matches.
- Each match: rank, name, registration number, area, detour (largest text), distance to pickup.
- Order by smallest detour first.
- Filter: "Show only detours up to" with a value in km.
- Map: driver pin, numbered passenger pins, UET marker and the highlighted route driver, passenger, UET.
- The selected match in the list and its route on the map are highlighted together.
- Rejected students are gray on the map, with a legend.
- Buttons: View Details, Change Limits.

8. Match Details
- One driver and one passenger, with the pickup route on a map.
- A clear comparison: direct trip 14.0 km, trip with pickup 14.8 km, detour 0.8 km.
- Show the calculation: 2.0 + 12.8 - 14.0 = 0.8 km.
- Two checks marked as passed: inside radius R, and under detour limit L.
- Text list of the main roads on the route.
- Back to Results button.

9. No Match and Error States
- One screen that shows four clearly separated message cards:
  No match found: suggest a larger R or L, with a Change Limits button.
  Home can't reach UET by road: with an Edit Location button.
  Car is full: the driver has 0 free seats, with an Edit Student button.
  Invalid value: for example a negative radius, with a clear correction.
- Each message says what happened and what to do next. Never blame the user.

10. Benchmark
- Choose the number of students: 50, 200 or 500. Button: Show Results.
- Bar chart: running time for variants A, B, C0, C1, C2 and D.
- Bar chart: number of junctions visited for each variant.
- Table: variant, time in ms, junctions visited, matches found, same result as A (Yes or No).
- A line that says when and on which computer the results were measured.
- Empty state: "No benchmark results saved yet".
- Export CSV button.
- Label the numbers "Sample data".

IMPORTANT
- Distances must match the sample case exactly on screens 6, 7 and 8.
- Do not add login, booking, payments, prices, chat, ratings, notifications, live tracking or AI features.
- Keep the map, colors and navigation the same as Set 01.
- Do not generate mobile app screens.
- Generate 5 separate complete screens, not one image with small previews.
```

## 4. Check, Fix and Save the Designs

### Check each screen

- Does it show only features from the approved proposal?
- Can a new student tell what to do within a few seconds?
- Is the detour the easiest number to find on the results screen?
- Do the distances match the sample case?
- Are the navigation bar, colors and buttons the same on every screen?

### Fix one screen at a time

Select the screen in Stitch and paste the prompt you need:

```text
Make the navigation bar, colors, fonts and buttons on this screen match the Students screen exactly. Change nothing else.
```

```text
Remove every feature that is not in my prompt, such as login, prices, chat or ratings. Keep the rest of the layout.
```

```text
Make a phone-width version of this web page. Put the map above the list, keep the text readable and make the buttons easy to tap.
```

Use the phone prompt on screens 6 and 7, because students are likely to use them on a phone.

### Save the work

1. Save a screenshot of each final screen as `docs/design/01-home.png`, `docs/design/02-students.png` and so on.
2. If your Stitch project offers it, export `DESIGN.md`, the file that holds the colors, fonts and spacing, into `docs/design/`.
3. Export the HTML too if you want it. Treat it as a reference for Phase 4, not as finished code.
4. Replace the draft screen list in `frontend/README.md` with the 10 screens above.
5. Commit and push.

### Draw the course diagrams

The course also asks for system design diagrams and flowcharts, which Stitch does not make. Draw these three in [draw.io](https://app.diagrams.net/) or on paper, and save them in `docs/diagrams/`:

- **Architecture:** browser, NiceGUI application, matching engine, data structures, CSV map and MySQL.
- **Matching flowchart:** from a driver’s request to the ranked list, including the no match path.
- **Data structures:** how a junction, its linked list of roads and a hash bucket look in memory.

## 5. Completion Criteria

This phase will be considered complete when:

- [ ] All 10 screens are designed, in the right order and in one style.
- [ ] No screen shows a feature outside the approved proposal.
- [ ] Screens 6 and 7 also have a phone version.
- [ ] You can explain what each screen does and which data structure works behind it.
- [ ] Screenshots are saved in `docs/design/` and pushed to GitHub.
- [ ] `frontend/README.md` lists the final screens.
- [ ] The three course diagrams are drawn.

## Important Instructions

- Do not write frontend code during this phase.
- Paste the prompts in order, in the same Stitch project.
- Do not put real students’ names, numbers or addresses into Stitch.
- Do not copy another platform’s design.
- The benchmark numbers in the design are samples. Never use them in the report; the real ones come from your own code in Phase 7.
- A good interface does not replace the DSA work. The guidelines say a graphical interface without proper DSA implementation will not be accepted.

The goal of this phase is to know exactly what every screen shows before you build it.
