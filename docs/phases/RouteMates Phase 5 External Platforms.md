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
- Save them as CSV files that your own graph will load.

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
"""Run once on the laptop: save the driving roads around UET Lahore as CSV files."""
import argparse
import csv
import math
from datetime import date
from pathlib import Path

import networkx as nx
import osmnx as ox
import requests

UET = (31.5799, 74.3561)   # latitude, longitude
DATA = Path(__file__).resolve().parent.parent / "data"

MAIN = "motorway|trunk|primary|secondary|tertiary|unclassified"
ALL = MAIN + "|residential|living_street"
KINDS = {"main": MAIN, "all": ALL, "service": ALL + "|service"}

CAR_TAGS = ["motorcar", "motor_vehicle", "vehicle", "access"]   # most specific first
MAX_UET_OFFSET_M = 1000


def road_filter(roads):
    """The road types to download. Footpaths, tracks and bus-only roads are not in the list."""
    return (
        f'["highway"~"^({KINDS[roads]})(_link)?$"]["area"!~"yes"]'
        '["service"!~"parking|driveway|drive-through|emergency_access|private"]'
    )


def open_to_cars(road):
    """In OpenStreetMap the most specific tag wins: motorcar=yes beats access=private."""
    for tag in CAR_TAGS:
        if tag in road:
            return road[tag] not in ("no", "private")
    return True


def download(roads, distance):
    """Get the roads, remove the ones closed to cars, then join road pieces between junctions."""
    ox.settings.useful_tags_way = list(set(ox.settings.useful_tags_way) | set(CAR_TAGS))
    try:
        graph = ox.graph_from_point(
            UET, dist=distance, custom_filter=road_filter(roads), simplify=False, retain_all=True)
    except requests.exceptions.RequestException as error:
        raise SystemExit(f"Could not reach the OpenStreetMap server. Try again later. ({error})")
    except ValueError as error:   # OSMnx raises this when the answer holds no roads
        raise SystemExit(f"OpenStreetMap returned no usable roads. Check UET and --distance. ({error})")

    closed = [(a, b, k) for a, b, k, d in graph.edges(keys=True, data=True) if not open_to_cars(d)]
    graph.remove_edges_from(closed)
    graph.remove_nodes_from(list(nx.isolates(graph)))
    if graph.number_of_edges() == 0:
        raise SystemExit("No road in this area is open to cars. No file was changed.")
    return ox.simplify_graph(graph), len(closed)


def find_uet(graph):
    """The junction nearest to UET that at least half of the map can drive to."""
    away = {n: ox.distance.great_circle(*UET, d["y"], d["x"]) for n, d in graph.nodes(data=True)}
    skipped = 0
    for node in sorted(away, key=lambda n: (away[n], n)):
        if away[node] > MAX_UET_OFFSET_M:
            break
        can_reach = len(nx.ancestors(graph, node)) + 1
        if can_reach * 2 >= len(graph):
            return node, away[node], skipped, len(graph) - can_reach
        skipped += 1
    raise SystemExit(f"No usable junction within {MAX_UET_OFFSET_M} m of UET. No file was changed.")


def text(value):
    """OSMnx gives a list when several OpenStreetMap roads were joined into one."""
    return " / ".join(str(v) for v in value) if isinstance(value, list) else str(value or "")


def road_points(graph, a, b, road):
    """The shape of the road from a to b, as (latitude, longitude) pairs."""
    start = (graph.nodes[a]["y"], graph.nodes[a]["x"])
    end = (graph.nodes[b]["y"], graph.nodes[b]["x"])
    if "geometry" not in road:
        return [start, end]
    points = [(lat, lon) for lon, lat in road["geometry"].coords]
    if points[0] != start or points[-1] != end:
        raise ValueError(f"Road {a} to {b} is not drawn in its travel direction")
    return points


def write(name, header, rows):
    DATA.mkdir(exist_ok=True)
    with open(DATA / name, "w", newline="", encoding="utf-8") as f:
        out = csv.writer(f)
        out.writerow(header)
        out.writerows(rows)


def save(graph, closed, roads, distance):
    pieces = sorted(nx.weakly_connected_components(graph), key=len, reverse=True)
    graph = graph.subgraph(pieces[0])
    uet, offset, skipped, cut_off = find_uet(graph)

    # Prepare everything first, so that an error never leaves half-written files.
    nodes = [[n, d["y"], d["x"]] for n, d in graph.nodes(data=True)]
    edges = [[a, b, math.ceil(d["length"]), text(d.get("name")), text(d.get("highway")),
              ";".join(f"{lat} {lon}" for lat, lon in road_points(graph, a, b, d))]
             for a, b, d in graph.edges(data=True)]
    info = [
        ["export_date", date.today().isoformat()],
        ["roads", roads],
        ["distance_m", distance],
        ["uet_id", uet],
        ["uet_junction_offset_m", round(offset)],
        ["nearer_junctions_skipped", skipped],
        ["junctions", len(nodes)],
        ["directed_edges", len(edges)],
        ["road_pieces_removed_closed_to_cars", closed],
        ["separate_pieces_found", len(pieces)],
        ["junctions_dropped_with_small_pieces", sum(len(p) for p in pieces[1:])],
        ["junctions_that_cannot_reach_uet", cut_off],
    ]
    write("nodes.csv", ["id", "lat", "lon"], nodes)
    write("edges.csv", ["from_id", "to_id", "length_m", "name", "kind", "points"], edges)
    write("map_info.csv", ["key", "value"], info)
    for key, value in info:
        print(f"{key}: {value}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--roads", choices=list(KINDS), default="all")
    parser.add_argument("--distance", type=int, default=15000, help="metres from UET to each side")
    args = parser.parse_args()
    save(*download(args.roads, args.distance), args.roads, args.distance)
```

4. Run it. It needs the internet and may take several minutes:

```
.venv\Scripts\python backend/scripts/export_map.py
```

5. Read the numbers that it prints and copy them into section 4. The proposal needs at least 300 junctions.
6. Open the three CSV files and check that they have rows. Commit them.

**Which roads are included, and why**

- Students live on small streets, so the script includes `residential`, `living_street` and `unclassified` roads. An earlier version of this document kept only motorway to tertiary roads. Homes would then have been attached to a main road that could be far away.
- Footpaths, cycle paths and tracks are left out, because they are not in the list.
- Roads closed to cars are removed after the download. OpenStreetMap has four tags for this, and the most specific one wins: `motorcar`, then `motor_vehicle`, then `vehicle`, then `access`. A road with `access=private` and `motorcar=yes` therefore stays, and a road with `motor_vehicle=private` goes.
- Service roads are left out by default. Most of them are fuel station lanes, private yards and similar shortcuts that a route should not use. Some are real public streets, so `--roads service` adds them, still without parking lanes and driveways. Use it if a home or the UET gate can only be reached by a service road.
- OSMnx has a ready-made `network_type="drive"`. It works in a similar way, but in version 2.2.0 it does not remove `busway` roads, so a bus-only road could be used as a car route. The list in the script avoids that.
- One-way roads stay one-way. OSMnx only ignores one-way rules for its `walk` network.

**How the UET junction is chosen**

The script takes the junction nearest to UET that at least half of the map can drive **to**. Cars do not need to drive away from it, because every trip ends there. It skips a nearer junction only when most of the map can't reach it, for example the start of a one-way exit road, and prints how many it skipped. If nothing suitable lies within 1000 m, it stops with a message.

**If the script stops with a message**

It checks for no internet answer, no roads, only closed roads and no usable UET junction. In each case it explains the problem and leaves your old CSV files as they were.

**If the map is too large**

With small streets included, 15 km can give many thousands of junctions. Do not remove roads only to reach a nicer number. First measure how long your own loading and one Dijkstra take in Phase 6. If they are too slow, choose one of these and write the choice in the report:

| Choice | Command ending | What you lose |
| --- | --- | --- |
| Smaller area | `--distance 8000` | Homes farther away can’t be used. Remove those areas from areas.csv |
| Fewer small streets | `--roads main` | Residential streets. Homes attach to the nearest larger road, so distances are less exact |

The distance is measured from UET to each side of a square, not along the road.

What the files contain:

- **nodes.csv:** one row per junction, with its id, latitude and longitude. These are the vertices.
- **edges.csv:** one row per direction of a road. These are the weighted edges. A two-way road has two rows and a one-way road has one, so your reversed graph will work correctly.
  - `length_m` is the road length in whole metres, always rounded up. Dijkstra uses only this column.
  - `kind` is the OpenStreetMap road type. The Road Map page uses it to draw only the main roads.
  - `points` is the shape of the road, as `latitude longitude` pairs separated by `;`, in the direction of travel. It is only for drawing. A straight road still has its two end points.
- **map_info.csv:** facts about this export, including `uet_id`. This is the junction that every search uses as UET.

Things to know about the data:

- Two junctions can be joined by more than one road. Each road has its own row, so keep them all.
- A road can start and end at the same junction. It is harmless, because it never makes a route shorter.
- Small groups of roads that are not connected to the main map are dropped, and the script prints how many junctions that removed.
- Some junctions can still fail to reach UET because of one-way roads at the edge of the map. The script prints that number too. **Your own BFS in Phase 6 must find the same number.**

The script can be written with AI help, because it only downloads data.

**A small task for Fareena:** create `backend/data/areas.csv` with the columns `name,lat,lon` and about 25 Lahore areas, such as Johar Town and Model Town. On openstreetmap.org, move the map to the area; its latitude and longitude appear in the page address. The Add Student form uses this list. Check that every area lies inside the exported map. An area outside it would be attached to a junction at the edge, which gives wrong distances.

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
| Map facts file | backend/data/map_info.csv |
| Database file | backend/data/routemates.db |
| UET junction | Read `uet_id` from map_info.csv. Do not type the UET location again in another file |
| Default R and L | 4 km and 2 km, the sample case from Phase 3 |

### Security rules

1. Keep `.env` in `.gitignore` anyway, in case a secret is added later.
2. Never put a password in code, a README, a screenshot or an AI prompt.
3. Never put a secret in `frontend/`. Everyone can read those files.
4. If a password or key is exposed, change it immediately.
5. Use only made-up students. The website has no login, so everyone with the link can read and change its data. A registration number with a home location is sensitive information.
6. Never put real student data on GitHub, in a screenshot or on the online website. Real use would first need login, permissions and privacy controls.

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
- Roads option and distance used:
- Number of junctions:
- Number of directed edges (a two-way road counts as two):
- Road pieces removed because they are closed to cars:
- Separate pieces found, and junctions dropped with them:
- Junctions that can’t reach UET:
- Distance from the UET point to the chosen UET junction:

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
2. `backend/data/nodes.csv`, `edges.csv` and `map_info.csv`, with at least 300 junctions.
3. `backend/data/areas.csv` from Fareena.
4. A PythonAnywhere account with a confirmed email.
5. The completed setup record in section 4.
6. A list of anything still pending, and the reason.

## 7. Completion Criteria

This phase will be considered complete when:

- [ ] The map export ran and printed at least 300 junctions.
- [ ] The UET junction is close to the real UET. Check `uet_junction_offset_m` and `nearer_junctions_skipped`, then search the junction’s latitude and longitude on openstreetmap.org and check that it is on a road that leads to a UET gate.
- [ ] Residential roads appear in the `kind` column, or the report says why they were left out.
- [ ] Every area in areas.csv lies inside the map.
- [ ] The four CSV files are on GitHub.
- [ ] The map loads in the frontend with the OpenStreetMap credit visible.
- [ ] The PythonAnywhere account is ready.
- [ ] `.venv`, `.env` and database files are not on GitHub.
- [ ] You can explain what one row of `nodes.csv` and one row of `edges.csv` mean in your graph.
- [ ] Pending items and problems are written down.

The purpose of this phase is to start the backend with real map data ready, without stopping to create accounts.
