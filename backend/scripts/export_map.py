"""Run once on the laptop: python -m backend.scripts.export_map --roads main

It saves the driving roads around UET Lahore as CSV files.
"""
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

from backend.scripts.gate_position import GATE
from backend.scripts.place_gate import place_gate

CENTRE = (31.5799, 74.3561)   # middle of the map only, not the destination

# Fill these in by hand. Phase 5 explains how.
GATE_NAME = "Gate 3"  # the UET gate that students enter by
UET_JUNCTION = 6248821812   # G.T. Road, the first junction after the gate. place_gate() then moves the end to the gate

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
    nodes, edges, info = place_gate(nodes, edges, info, GATE)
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
