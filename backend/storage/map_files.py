"""Read the CSV files that scripts/export_map.py made, and check that they belong together."""
import csv

from backend import config
from backend.models import Road


class MapFileError(Exception):
    """The map files are missing or do not fit together."""


class MapFiles:
    """The contents of nodes.csv, edges.csv, map_info.csv and areas.csv."""

    def __init__(self):
        self.junctions = []   # [id, latitude, longitude]
        self.roads = []       # Road objects
        self.info = {}        # key -> value, all text
        self.areas = []       # [name, latitude, longitude]


def read_rows(file_name):
    """Return the rows of one CSV file, each as a dict of column name -> text."""
    path = config.DATA_FOLDER / file_name
    if not path.exists():
        raise MapFileError(f"{file_name} is missing. Run backend/scripts/export_map.py first.")
    try:
        with open(path, newline="", encoding="utf-8") as file:
            return list(csv.DictReader(file))
    except (OSError, csv.Error) as error:
        raise MapFileError(f"{file_name} could not be read: {error}") from error


def read_points(text):
    """Turn "31.5 74.3;31.6 74.4" into [[31.5, 74.3], [31.6, 74.4]]."""
    points = []
    for pair in text.split(";"):
        if pair:
            latitude, longitude = pair.split(" ")
            points.append([float(latitude), float(longitude)])
    return points


def read_map_files():
    """Read and check all four files. Raises MapFileError with a clear message."""
    files = MapFiles()
    try:
        for row in read_rows("nodes.csv"):
            files.junctions.append([int(row["id"]), float(row["lat"]), float(row["lon"])])
        for row in read_rows("edges.csv"):
            files.roads.append(Road(int(row["from_id"]), int(row["to_id"]), int(row["length_m"]),
                                    row["name"], row["kind"], read_points(row["points"])))
        for row in read_rows("map_info.csv"):
            files.info[row["key"]] = row["value"]
        if (config.DATA_FOLDER / "areas.csv").exists():
            for row in read_rows("areas.csv"):
                files.areas.append([row["name"], float(row["lat"]), float(row["lon"])])
    except (KeyError, ValueError, TypeError, AttributeError) as error:      # the last two: a row that ends too early
        raise MapFileError(f"A map file has a wrong or missing value: {error}") from error
    check(files)
    return files


def check(files):
    """Compare the rows with the totals in map_info.csv. This finds files from different exports."""
    if not files.junctions:
        raise MapFileError("The map has no junctions.")
    known_ids = {junction[0] for junction in files.junctions}
    if len(known_ids) != len(files.junctions):
        raise MapFileError("nodes.csv holds the same junction twice.")
    for junction in files.junctions:
        if not (abs(junction[1]) <= 90 and abs(junction[2]) <= 180):       # also refuses nan
            raise MapFileError(f"Junction {junction[0]} has no real position.")
    for road in files.roads:
        if road.from_id not in known_ids or road.to_id not in known_ids:
            raise MapFileError(f"A road joins an unknown junction: {road.from_id} to {road.to_id}.")
        if road.metres < 0:
            raise MapFileError(f"The road {road.from_id} to {road.to_id} has a negative length.")
        if len(road.points) < 2:
            raise MapFileError(f"The road {road.from_id} to {road.to_id} has no shape.")
    totals = {
        "junctions": len(files.junctions),
        "directed_edges": len(files.roads),
        "total_length_m": sum(road.metres for road in files.roads),
    }
    for key, value in totals.items():
        if files.info.get(key) != str(value):
            raise MapFileError(
                f"map_info.csv says {key} = {files.info.get(key)}, but the files hold {value}. Export the map again.")
    if not files.info.get("uet_id", "").isdigit() or int(files.info["uet_id"]) not in known_ids:
        raise MapFileError("The UET junction in map_info.csv is not in nodes.csv.")
