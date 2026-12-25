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

- Muhammad Luqman Butt (2025-CS-350)
- Fareena Zafar (2025-CS-343)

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
- frontend/ : pages, styling, JavaScript and the map (added in Phase 2)
- backend/ : data structures, algorithms, matching, database, Flask (added in Phase 2)

## Planned tools

- Backend: Python 3.12, Flask, SQLite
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
