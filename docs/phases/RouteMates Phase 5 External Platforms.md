# RouteMates Phase 5: External Platforms

Dec 25, 2026 · @Luqman Butt

## What this phase covers

### Objective

Before starting the backend, set up the outside services RouteMates needs and download the real road map of Lahore.

RouteMates needs only four services. All are free, and none of them gives you a secret API key.

| Service | Used for | Account needed |
| --- | --- | --- |
| GitHub | Source code | Yes, from Phase 2 |
| OpenStreetMap, through OSMnx | Real roads and junctions, exported once to CSV | No |
| Leaflet with OpenStreetMap tiles | Map picture in the browser | No |
| PythonAnywhere | Free hosting in Phase 8 | Yes |

The database is SQLite. It is a file inside your project, so it needs no service or account.

This phase is about accounts and map data. Do not start the backend or upload the website yet.

## 1. Account Setup Instructions

The example asks for a separate Gmail account, because it has many services and a team that owns them. RouteMates has two accounts, so your own email is enough. Create a separate project email only if you prefer one.

1. Use an email address you can always open, because hosting reminders go there.
2. Use a strong, different password for each account, and save it in a password manager.
3. Turn on two-factor authentication on GitHub, and on PythonAnywhere if it is offered.
4. Do not share passwords, even with Fareena. Give access through the GitHub invite instead.
5. Do not enter card details anywhere. Nothing in this project needs a paid plan.

## 2. External Services to Configure

### A. GitHub – Source Code

Website: [github.com](https://github.com/)

Purpose:

- Store the source code and its history.
- Share the work with Fareena.
- Copy the code to the host in Phase 8.

Setup instructions:

1. Check that the `routemates` repository from Phase 2 is up to date.
2. Check that Fareena has accepted the invite.
3. Check that `.venv`, `.env` and `*.db` are in `.gitignore`.

No API key is required.

### B. OpenStreetMap with OSMnx – Road Data

Website: [openstreetmap.org](https://www.openstreetmap.org/) Documentation: [OSMnx](https://osmnx.readthedocs.io/)

Purpose:

- Provide the real junctions and roads around UET Lahore.
- Save them as two CSV files that your own graph will load.

OSMnx runs **once, on your laptop**. It is never installed on the host and never finds a route, as the approved proposal says. Your own Dijkstra does that.

Setup instructions:

1. Create `backend/requirements-map.txt` with one line:

```
osmnx==2.2.0
```

2. Install it from the main `routemates` folder:

```
.venv\Scripts\python -m pip install -r backend/requirements-map.txt
```

3. Create `backend/scripts/export_map.py` with this code:

```python
"""Run once on the laptop: save the main roads around UET Lahore as CSV files."""
import csv
from pathlib import Path

import osmnx as ox

UET = (31.5799, 74.3561)   # latitude, longitude
DISTANCE_M = 15000         # how far to look from UET, in metres
ROADS = '["highway"~"^(motorway|trunk|primary|secondary|tertiary)(_link)?$"]'
DATA = Path(__file__).resolve().parent.parent / "data"


def save(graph):
    DATA.mkdir(exist_ok=True)
    with open(DATA / "nodes.csv", "w", newline="", encoding="utf-8") as f:
        out = csv.writer(f)
        out.writerow(["id", "lat", "lon"])
        for node, d in graph.nodes(data=True):
            out.writerow([node, d["y"], d["x"]])

    with open(DATA / "edges.csv", "w", newline="", encoding="utf-8") as f:
        out = csv.writer(f)
        out.writerow(["from_id", "to_id", "length_m", "name", "points"])
        for a, b, d in graph.edges(data=True):
            name = d.get("name", "")
            if isinstance(name, list):
                name = " / ".join(name)
            line = d["geometry"].coords if "geometry" in d else []
            points = ";".join(f"{lat:.6f} {lon:.6f}" for lon, lat in line)
            out.writerow([a, b, round(d["length"], 1), name, points])

    print("Junctions:", graph.number_of_nodes())
    print("Roads:", graph.number_of_edges())


if __name__ == "__main__":
    save(ox.graph_from_point(UET, dist=DISTANCE_M, custom_filter=ROADS))
```

4. Run it. It needs the internet and may take a few minutes:

```
.venv\Scripts\python backend/scripts/export_map.py
```

5. Read the junction count that it prints:
   - Below 300: the proposal needs at least 300. Add `|residential` after `tertiary` in `ROADS` and run again.
   - Above about 5,000: change `DISTANCE_M` to 10000 and run again, so that brute force does not become too slow. This upper number is a suggestion, not a course rule.
6. Open both CSV files and check that they have rows. Commit them.

What the files contain:

- **nodes.csv:** one row per junction, with its id, latitude and longitude. These are the vertices.
- **edges.csv:** one row per direction of a road, with its length in metres. These are the weighted edges. A two-way road has two rows and a one-way road has one, so your reversed graph will work correctly.
- **points:** the shape of a curved road, used only for drawing. An empty value means a straight line.

The script can be written with AI help, because it only downloads data.

**A small task for Fareena:** create `backend/data/areas.csv` with the columns `name,lat,lon` and about 25 Lahore areas, such as Johar Town and Model Town. On openstreetmap.org, move the map to the area; its latitude and longitude appear in the page address. The Add Student form uses this list.

### C. Leaflet and OpenStreetMap Tiles – Map Display

Website: [leafletjs.com](https://leafletjs.com/) Rules: [OpenStreetMap tile policy](https://operations.osmfoundation.org/policies/tiles/)

Purpose:

- Show the map, pins and route line in the browser.

Setup instructions:

1. Nothing to sign up for. Check that the map from Phase 4 loads at `http://localhost:5500`.
2. Check that “© OpenStreetMap contributors” is visible on the map.
3. Check that the tile address is written in only one place, `js/map.js`.

Important:

- Do not download map tiles in bulk. The policy forbids it.
- The tile service is free but has no guarantee. If tiles fail during the demonstration, the pins and route line can still be drawn. Keep screenshots as a backup.

### D. PythonAnywhere – Free Hosting

Website: [pythonanywhere.com](https://www.pythonanywhere.com/) Documentation: [free account features](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/)

Purpose:

- Run the Flask website online for free in Phase 8.

Setup instructions:

1. Create a free Beginner account. Choose the username carefully, because it becomes your web address: `username.pythonanywhere.com`. Try `routemates` first.
2. Confirm your email address.
3. Open the Web page of the dashboard and look around. Do not create a web app yet.

Limits of a free account created now:

| Limit | What it means for RouteMates |
| --- | --- |
| 1 web app with 1 worker | Enough. It handles one request at a time. |
| 512 MiB of disk | Enough for Flask and the CSV files. Do not install OSMnx there. |
| 100 CPU seconds | Run the benchmark on your laptop and only show the saved results online. |
| 1 month expiry | The site can go offline after a month. Log in and check it a day before the demonstration. |

## 3. Configuration and Environment Variables (.env)

The example keeps its API keys in a `.env` file. RouteMates has no API keys, so it does not need `.env` or `.env.example` now.

It has a few ordinary settings. Note them here, and in Phase 6 put them in one file, `backend/config.py`:

| Setting | Value |
| --- | --- |
| Junctions file | backend/data/nodes.csv |
| Roads file | backend/data/edges.csv |
| Areas file | backend/data/areas.csv |
| Database file | backend/data/routemates.db |
| UET location | 31.5799, 74.3561 |
| Default R and L | 4 km and 2 km, the sample case from Phase 3 |

### Security rules

1. Keep `.env` in `.gitignore` anyway, in case a secret is added later.
2. Never put a password in code, a README, a screenshot or an AI prompt.
3. Never put a secret in `frontend/`. Everyone can read those files.
4. If a password or key is exposed, change it immediately.
5. Use only made-up students. The website has no login, so its data is public.

## 4. Setup Record

Fill in this table as you finish each service. Do not write passwords in it.

| Service | Account or project name | Setup finished | Problem or pending item |
| --- | --- | --- | --- |
| GitHub |  |  |  |
| OpenStreetMap export | No account |  |  |
| Leaflet and tiles | No account |  |  |
| PythonAnywhere |  |  |  |

Write these down for the final report:

- Date of the map export:
- Number of junctions:
- Number of roads:

## 5. Services We Are Not Using

| Service | Why RouteMates does not need it |
| --- | --- |
| MongoDB Atlas | The approved proposal uses SQLite, which needs no account. |
| Cloudflare R2 | Students do not upload files. |
| Cloudflare Workers | Flask is the only server. |
| OpenAI | The matching must come from your own algorithms. |
| Resend | There is no login, so there are no emails to send. |
| Google Maps or a routing API | It would find the route for you. Finding it yourself is the project. |
| Payment, SMS and push notification services | They are outside the approved proposal. |

## 6. Final Deliverables

At the end of this phase, you should have:

1. `backend/scripts/export_map.py` and `backend/requirements-map.txt`.
2. `backend/data/nodes.csv` and `backend/data/edges.csv`, with at least 300 junctions.
3. `backend/data/areas.csv` from Fareena.
4. A PythonAnywhere account with a confirmed email.
5. The completed setup record in section 4.
6. A list of anything still pending, and the reason.

## 7. Completion Criteria

This phase will be considered complete when:

- [ ] The map export ran and printed at least 300 junctions.
- [ ] The three CSV files are on GitHub.
- [ ] The map loads in the frontend with the OpenStreetMap credit visible.
- [ ] The PythonAnywhere account is ready.
- [ ] `.venv`, `.env` and database files are not on GitHub.
- [ ] You can explain what one row of `nodes.csv` and one row of `edges.csv` mean in your graph.
- [ ] Pending items and problems are written down.

The purpose of this phase is to start the backend with real map data ready, without stopping to create accounts.
