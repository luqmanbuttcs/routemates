"""Put the destination exactly at UET Gate 3: python -m backend.scripts.place_gate

G.T. Road is a divided road. The gate is on the side that runs east, between two junctions. The first
version used the next junction, 179 m after the gate. A driver from the east could reach that junction
through a gap in the divider without ever passing the gate, so those routes ended in the wrong place.

This script cuts the road beside the gate into two pieces and makes the cut the destination. Now every
route has to arrive on the correct side of the road and pass the gate. It uses no internet, and it
changes nothing when the gate is already in the files. export_map.py calls it after every new export.
"""
import csv
import math
from collections import deque

from backend import config

GATE_ID = 1                      # OpenStreetMap ids of real junctions here are far larger
GATE_NAME = "UET Gate 3"
MAX_GATE_OFFSET_METRES = 60      # farther than this means the road beside the gate is not on the map
METRES_PER_DEGREE = 111_195


def closest_point(points, gate):
    """Find the point of a road that is nearest to the gate.

    Returns (metres from the gate, piece number, [lat, lon], metres along the drawn road, drawn length).
    Over such a short distance the map can be treated as flat.
    """
    lat_scale = METRES_PER_DEGREE
    lon_scale = METRES_PER_DEGREE * math.cos(math.radians(gate[0]))
    best = None
    length = 0
    for number in range(len(points) - 1):
        x1, y1 = (points[number][1] - gate[1]) * lon_scale, (points[number][0] - gate[0]) * lat_scale
        x2, y2 = (points[number + 1][1] - gate[1]) * lon_scale, (points[number + 1][0] - gate[0]) * lat_scale
        piece = math.hypot(x2 - x1, y2 - y1)
        share = 0
        if piece > 0:
            share = max(0, min(1, -(x1 * (x2 - x1) + y1 * (y2 - y1)) / piece ** 2))
        x, y = x1 + share * (x2 - x1), y1 + share * (y2 - y1)
        away = math.hypot(x, y)
        if best is None or away < best[0]:
            point = [round(gate[0] + y / lat_scale, 7), round(gate[1] + x / lon_scale, 7)]
            best = (away, number, point, length + share * piece)
        length += piece
    return (*best, length)


def read_points(text):
    return [[float(part) for part in pair.split(" ")] for pair in text.split(";")]


def write_points(points):
    return ";".join(f"{lat} {lon}" for lat, lon in points)


def split_road(nodes, edges, gate):
    """Return new node rows and edge rows with the gate as a junction, and its distance from the gate.

    nodes: [id, lat, lon]. edges: [from_id, to_id, metres, name, kind, points as text].
    """
    chosen = None
    for index, edge in enumerate(edges):
        found = closest_point(read_points(edge[5]), gate)
        if chosen is None or found[0] < chosen[1][0]:
            chosen = (index, found)
    index, (away, number, point, along, drawn) = chosen
    if away > MAX_GATE_OFFSET_METRES:
        raise SystemExit(f"The nearest road is {away:.0f} m from the gate. Check the coordinates and the export.")
    start, end, metres, name, kind, text = edges[index]
    for other in edges:
        if other[0] == end and other[1] == start and other[2] == metres:
            raise SystemExit("The road beside the gate is two-way. Then both directions must be cut.")
    points = read_points(text)
    first = round(int(metres) * along / drawn)
    before = [start, GATE_ID, first, name, kind, write_points(points[:number + 1] + [point])]
    after = [GATE_ID, end, int(metres) - first, name, kind, write_points([point] + points[number + 1:])]
    return nodes + [[GATE_ID, *point]], edges[:index] + [before, after] + edges[index + 1:], round(away)


def count_cut_off(nodes, edges, target):
    """How many junctions have no road to the target. The application checks this number with its own BFS."""
    arriving = {node[0]: [] for node in nodes}
    for edge in edges:
        arriving[edge[1]].append(edge[0])
    reached = {target}
    waiting = deque([target])
    while waiting:
        for start in arriving[waiting.popleft()]:
            if start not in reached:
                reached.add(start)
                waiting.append(start)
    return len(nodes) - len(reached)


def place_gate(nodes, edges, info, gate):
    """Return (nodes, edges, info) with the gate as the destination. info is a list of [key, value]."""
    nodes, edges, away = split_road(nodes, edges, gate)
    changed = {"uet_id": GATE_ID, "uet_junction_offset_m": away, "junctions": len(nodes),
               "directed_edges": len(edges),
               "junctions_that_cannot_reach_uet": count_cut_off(nodes, edges, GATE_ID)}
    return nodes, edges, [[key, changed.get(key, value)] for key, value in info]


def read(name):
    with open(config.DATA_FOLDER / name, newline="", encoding="utf-8") as file:
        rows = list(csv.reader(file))
    return rows[0], rows[1:]


def write(name, header, rows):
    with open(config.DATA_FOLDER / name, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(rows)


def main():
    from backend.scripts.gate_position import GATE
    node_header, node_rows = read("nodes.csv")
    edge_header, edge_rows = read("edges.csv")
    info_header, info = read("map_info.csv")
    nodes = [[int(row[0]), row[1], row[2]] for row in node_rows]
    edges = [[int(row[0]), int(row[1]), int(row[2]), *row[3:]] for row in edge_rows]
    if any(node[0] == GATE_ID for node in nodes):
        raise SystemExit("The gate is already on the map. Nothing was changed.")
    nodes, edges, info = place_gate(nodes, edges, info, GATE)
    write("nodes.csv", node_header, nodes)
    write("edges.csv", edge_header, edges)
    write("map_info.csv", info_header, info)
    for key, value in info[:10]:
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
