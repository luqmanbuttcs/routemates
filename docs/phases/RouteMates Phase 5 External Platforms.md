# RouteMates Phase 5: External Platforms

Dec 25, 2026 · @Luqman Butt

> **First version:** this page describes the version without accounts, up to commit `2d23772`. The present application has three portals and
> bookings. See [the architecture](../architecture-update.md).

> **Updated 26 Dec 2026:** RouteMates now uses NiceGUI, MySQL and Railway. Where this page still says
> Flask, HTML/CSS/JavaScript or PythonAnywhere, follow [the architecture update](../architecture-update.md).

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

The database is MySQL Community Server on the laptop, and a separate MySQL service on Railway online.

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

1. `requirements-map.txt` in the main folder has one line:

```
osmnx==2.2.0
```

2. Install it from the main `routemates` folder:

```
.venv\Scripts\python -m pip install -r requirements-map.txt
```

3. Create `backend/scripts/export_map.py` with this code:

```python
"""Run once on the laptop: save the driving roads around UET Lahore as CSV files."""
import argparse
import csv
import math
import os
import sys
from collections import Counter
from datetime import date
from pathlib import Path

import networkx as nx
import osmnx as ox
import requests

CENTRE = (31.5799, 74.3561)   # middle of the map only, not the destination

# Fill these in by hand. Phase 5 explains how.
GATE_NAME = "Gate 3"  # the UET gate that students enter by
GATE = (31.57697, 74.35668)   # its position, as (latitude, longitude); confirmed by Luqman on 26 Dec 2026
UET_JUNCTION = 6248821812   # G.T. Road, the first junction after the gate on the same side of the road

DATA = Path(__file__).resolve().parent.parent / "data"

MAIN = "motorway|trunk|primary|secondary|tertiary|unclassified"
ALL = MAIN + "|residential|living_street"
KINDS = {"main": MAIN, "all": ALL, "service": ALL + "|service"}

# Access policy: a road is used only if everyone may drive on it.
CAR_TAGS = ["motorcar", "motor_vehicle", "vehicle", "access"]   # most specific first
OPEN_VALUES = ["yes", "permissive", "designated"]
# Rules that change with the time of day. A road that has one is not used at all.
CONDITIONAL_TAGS = [f"{tag}:conditional" for tag in CAR_TAGS + ["oneway"]]


def road_filter(roads):
    """The road types to download. Footpaths, tracks and bus-only roads are not in the list."""
    return (
        f'["highway"~"^({KINDS[roads]})(_link)?$"]["area"!~"yes"]'
        '["service"!~"parking|driveway|drive-through|emergency_access|private"]'
    )


def closed_by(road):
    """Return the tag that closes this road to the public, such as "access=private", or None if it is open.

    A rule that depends on the time closes the road. Otherwise the most specific tag decides. A road with none of the tags is a normal public road.
    Any value outside OPEN_VALUES closes the road, including values nobody expected.
    """
    for tag in CONDITIONAL_TAGS:
        if tag in road:
            return tag
    for tag in CAR_TAGS:
        if tag in road:
            return None if road[tag] in OPEN_VALUES else f"{tag}={road[tag]}"
    return None


def download(roads, distance):
    """Get the roads, remove the ones closed to cars, then join road pieces between junctions."""
    ox.settings.useful_tags_way = list(set(ox.settings.useful_tags_way) | set(CAR_TAGS + CONDITIONAL_TAGS))
    try:
        graph = ox.graph_from_point(
            CENTRE, dist=distance, custom_filter=road_filter(roads), simplify=False, retain_all=True)
    except requests.exceptions.RequestException as error:
        raise SystemExit(f"Could not reach the OpenStreetMap server. Try again later. ({error})")
    except ValueError as error:   # OSMnx raises this when the answer holds no roads
        raise SystemExit(f"OpenStreetMap returned no usable roads. Check CENTRE and --distance. ({error})")

    closed = [(a, b, k, closed_by(d)) for a, b, k, d in graph.edges(keys=True, data=True) if closed_by(d)]
    graph.remove_edges_from([road[:3] for road in closed])
    graph.remove_nodes_from(list(nx.isolates(graph)))
    if graph.number_of_edges() == 0:
        raise SystemExit("No road in this area is open to cars. No file was changed.")
    return ox.simplify_graph(graph), Counter(reason for *_, reason in closed)


def metres_from_gate(graph, node):
    return ox.distance.great_circle(*GATE, graph.nodes[node]["y"], graph.nodes[node]["x"])


def show_junctions(graph):
    """Print the ten junctions nearest to the gate, so that you can check them on the map."""
    print(f"Junctions nearest to {GATE_NAME}:")
    for node in sorted(graph, key=lambda n: (metres_from_gate(graph, n), n))[:10]:
        names = {text(d.get("name")) or "no name" for *_, d in graph.in_edges(node, data=True)}
        print(f"\n{node}  {metres_from_gate(graph, node):.0f} m from the gate")
        print(f"  roads arriving: {', '.join(sorted(names)) or 'none'}")
        print(f"  junctions that can drive here: {len(nx.ancestors(graph, node))} of {len(graph) - 1}")
        print(f"  https://www.openstreetmap.org/node/{node}")
    print("\nNo file was changed. Check these on the map, set UET_JUNCTION, and run again.")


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


def save_together(tables):
    """Replace all the files, or none of them. The old files come back if anything fails."""
    DATA.mkdir(exist_ok=True)
    new = {name: DATA / (name + ".new") for name in tables}
    old = {name: DATA / (name + ".old") for name in tables}
    try:
        for name, (header, rows) in tables.items():
            with open(new[name], "w", newline="", encoding="utf-8") as f:
                out = csv.writer(f)
                out.writerow(header)
                out.writerows(rows)
        moved = []
        try:
            for name in tables:
                had_old = (DATA / name).exists()
                if had_old:
                    os.replace(DATA / name, old[name])
                moved.append((name, had_old))
                os.replace(new[name], DATA / name)
        except OSError:
            for name, had_old in moved:
                if had_old:
                    os.replace(old[name], DATA / name)
                else:
                    (DATA / name).unlink(missing_ok=True)
            raise
    except OSError as error:
        raise SystemExit(f"Could not save the files, so the old ones were kept. Close them in Excel. ({error})")
    finally:
        for path in new.values():
            path.unlink(missing_ok=True)
    for path in old.values():
        path.unlink(missing_ok=True)


def save(graph, closed, roads, distance):
    if UET_JUNCTION not in graph:
        raise SystemExit(f"Junction {UET_JUNCTION} is not on this map. Set UET_JUNCTION = None and choose again.")
    pieces = list(nx.weakly_connected_components(graph))
    everything = len(graph)
    graph = graph.subgraph(next(p for p in pieces if UET_JUNCTION in p))
    can_reach = len(nx.ancestors(graph, UET_JUNCTION))
    if can_reach == 0:
        raise SystemExit(f"No road leads to junction {UET_JUNCTION}. Choose another one.")

    nodes = [[n, d["y"], d["x"]] for n, d in graph.nodes(data=True)]
    edges = [[a, b, math.ceil(d["length"]), text(d.get("name")), text(d.get("highway")),
              ";".join(f"{lat} {lon}" for lat, lon in road_points(graph, a, b, d))]
             for a, b, d in graph.edges(data=True)]
    info = [
        ["export_date", date.today().isoformat()],
        ["roads", roads],
        ["distance_m", distance],
        ["uet_gate", GATE_NAME],
        ["uet_id", UET_JUNCTION],
        ["uet_junction_offset_m", round(metres_from_gate(graph, UET_JUNCTION))],
        ["junctions", len(nodes)],
        ["directed_edges", len(edges)],
        ["total_length_m", sum(edge[2] for edge in edges)],
        ["junctions_that_cannot_reach_uet", len(nodes) - 1 - can_reach],
        ["separate_pieces_found", len(pieces)],
        ["junctions_dropped_in_other_pieces", everything - len(nodes)],
        ["road_pieces_removed_not_public", sum(closed.values())],
    ] + [[f"removed {reason}", count] for reason, count in closed.most_common()]
    save_together({
        "nodes.csv": (["id", "lat", "lon"], nodes),
        "edges.csv": (["from_id", "to_id", "length_m", "name", "kind", "points"], edges),
        "map_info.csv": (["key", "value"], info),
    })
    for key, value in info:
        print(f"{key}: {value}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # Urdu road names stop a Windows terminal otherwise
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--roads", choices=list(KINDS), default="all")
    parser.add_argument("--distance", type=int, default=15000, help="metres from CENTRE to each side")
    args = parser.parse_args()
    if GATE is None:
        raise SystemExit(f"Set GATE, the position of {GATE_NAME}, at the top of this file first. Phase 5 explains how.")
    road_map, not_public = download(args.roads, args.distance)
    if UET_JUNCTION is None:
        show_junctions(road_map)
    else:
        save(road_map, not_public, args.roads, args.distance)
```

4. Choose the UET entrance by hand. Every distance in RouteMates ends there, so do not let the script guess it.
   1. RouteMates uses **Gate 3**, where students enter UET. Luqman confirmed its position, 31.57697, 74.35668, on 26 December 2026. The steps below are only needed to choose another gate.
   2. On openstreetmap.org, move the map until Gate 3 is exactly in the middle at the highest zoom. Its latitude and longitude appear in the page address.
   3. Write the position in `GATE`, for example `GATE = (31.0000, 74.0000)` with your own numbers. Leave `UET_JUNCTION = None`.
5. Run the script. It needs the internet and may take several minutes:

```
.venv\Scripts\python backend/scripts/export_map.py
```

   This first run saves nothing. It lists the ten junctions nearest to the gate, with a link to each one on the map.

6. Open the links and choose the junction where a driver arrives at the gate. The nearest one is not always right. Check that:
   - it is on the correct side of the road, and not on a flyover, underpass or the exit lane,
   - a car can reach it in the legal direction and then enter the gate,
   - “junctions that can drive here” is close to the total. A small number means a one-way exit or a cut-off road.
7. Put its id in `UET_JUNCTION` and run the script again. Now it saves the CSV files and prints a report.
8. Copy the numbers into section 4. The proposal needs at least 300 junctions.
9. Open the three CSV files, check that they have rows, close them, and commit them with the script.

**Which roads are included, and why**

- Students live on small streets, so the script includes `residential`, `living_street` and `unclassified` roads. An earlier version of this document kept only motorway to tertiary roads. Homes would then have been attached to a main road that could be far away.
- Footpaths, cycle paths and tracks are left out, because they are not in the list.
- A road is used only if everyone may drive on it. This is the access policy:

| Tag on the road | Decision |
| --- | --- |
| No access tag at all | Used. It is a normal public road |
| `yes`, `permissive`, `designated` | Used |
| `no`, `private` | Removed |
| `destination`, `customers`, `delivery`, `permit` | Removed. Only some drivers may use them, and Dijkstra could send anyone through |
| Any other value | Removed, because its meaning is not certain |
| Any of these tags, or `oneway`, with `:conditional` | Removed, because the rule changes with the time |

OpenStreetMap has four tags for this, and the most specific one decides: `motorcar`, then `motor_vehicle`, then `vehicle`, then `access`. A road with `access=private` and `motorcar=yes` therefore stays.

A road with a time-dependent rule for cars, such as `motor_vehicle:conditional` or `access:conditional`, is removed too, even if it is open for most of the day. RouteMates has no travel times, so it can’t know when the road is closed. The same is done for `oneway:conditional`, where the direction changes with the time. Rules for lorries only do not matter.

Two things are still not read, so mention them as limits in the report: turn restrictions, such as “no right turn”, and rules that OpenStreetMap does not contain.

The report prints how many road pieces each value or conditional rule removed. If one of them removes many roads where students live, look at some of them on the map and decide whether the policy should change. Write the decision in the report.

- Service roads are left out by default. Most of them are fuel station lanes, private yards and similar shortcuts that a route should not use. Some are real public streets, so `--roads service` adds them, still without parking lanes and driveways. Use it if a home or the UET gate can only be reached by a service road.
- OSMnx has a ready-made `network_type="drive"`. It works in a similar way, but in version 2.2.0 it does not remove `busway` roads, so a bus-only road could be used as a car route. The list in the script avoids that.
- One-way roads stay one-way. OSMnx only ignores one-way rules for its `walk` network.

**If the script stops with a message**

It checks for a missing gate, no answer from the internet, no roads, only closed roads, and a UET junction that is not on the map or can’t be reached. In each case it explains the problem and saves nothing.

**How the files are saved**

The three files belong together. The script writes three temporary files first, and replaces the real ones only when all three are complete. If a replacement fails, for example because a file is open in Excel, it puts the old files back.

Three files can’t be replaced in one single step, so a power cut at that exact moment could still leave a mixture. `map_info.csv` therefore holds the number of junctions, the number of directed edges and the total length. Your map loader compares them in Phase 6 and refuses a set that does not match. If that happens, run the export again.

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
- **map_info.csv:** facts about this export, including `uet_id`, the junction you chose. Every search uses it as UET.

Things to know about the data:

- Two junctions can be joined by more than one road. Each road has its own row, so keep them all.
- A road can start and end at the same junction. It is harmless, because it never makes a route shorter.
- Only the roads connected to your UET junction are kept. The script prints how many junctions were dropped with the other pieces. If that number is large, the UET junction is probably on a cut-off road.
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
| Database | MYSQLHOST, MYSQLPORT, MYSQLUSER, MYSQLPASSWORD and MYSQLDATABASE in `.env` |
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

- Date of the map export: 26 December 2026
- Roads option and distance used: `--roads main`, 15000 m to each side
- Number of junctions: 7,722
- Number of directed edges (a two-way road counts as two): 15,813
- Position of Gate 3, junction id, who checked it on the map, and the date: 31.57697, 74.35668, confirmed by Luqman on 26 December 2026. OpenStreetMap has a gate here, on a road named Gate-3 Road. Junction 6248821812 was chosen from the road data: it is the first junction after the gate on the gate's own side of G.T. Road
- Road pieces removed because they are not public, by tag value: 300 (access=no 270, access=private 14, motor_vehicle=destination 12, motor_vehicle=no 4)
- Separate pieces found, and junctions dropped with them: 127 pieces, 324 junctions
- Junctions that can’t reach UET: 149
- Distance from the gate to the chosen UET junction: 179 m in a straight line. Every route ends at this junction, so a driver from the west passes the gate just before the end of the route

## 5. Services We Are Not Using

| Service | Why RouteMates does not need it |
| --- | --- |
| MongoDB Atlas | RouteMates uses MySQL. |
| Cloudflare R2 | Students do not upload files. |
| Cloudflare Workers | Flask is the only server. |
| OpenAI | The matching must come from your own algorithms. |
| Resend | There is no login, so there are no emails to send. |
| Google Maps or a routing API | It would find the route for you. Finding it yourself is the project. |
| Payment, SMS and push notification services | They are outside the approved proposal. |

## 6. Final Deliverables

At the end of this phase, you should have:

1. `backend/scripts/export_map.py` and `requirements-map.txt`.
2. `backend/data/nodes.csv`, `edges.csv` and `map_info.csv`, with at least 300 junctions.
3. `backend/data/areas.csv` from Fareena.
4. A PythonAnywhere account with a confirmed email.
5. The completed setup record in section 4.
6. A list of anything still pending, and the reason.

## 7. Completion Criteria

This phase will be considered complete when:

- [ ] The map export ran and printed at least 300 junctions.
- [ ] The position of Gate 3 was read from the map, and its junction was checked by eye on openstreetmap.org.
- [ ] You looked at the list of removed access values and agree with it.
- [ ] Residential roads appear in the `kind` column, or the report says why they were left out.
- [ ] Every area in areas.csv lies inside the map.
- [ ] The four CSV files are on GitHub.
- [ ] The map loads in the frontend with the OpenStreetMap credit visible.
- [ ] The PythonAnywhere account is ready.
- [ ] `.venv`, `.env` and database files are not on GitHub.
- [ ] You can explain what one row of `nodes.csv` and one row of `edges.csv` mean in your graph.
- [ ] Pending items and problems are written down.

The purpose of this phase is to start the backend with real map data ready, without stopping to create accounts.
