"""Measure all six variants: .venv\\Scripts\\python -m backend.benchmark.run_benchmark

It uses the real road map and the matching code of the application, without MySQL and without the
website. Riders are made up with a fixed seed and are not saved. The result goes to backend/data/benchmark.csv, which the
Benchmark page shows.

Variant A runs one Dijkstra for every rider, so 500 riders take a while. Try --drivers 1 first.
"""
import argparse
import csv
import random
import statistics
import time

from backend import config
from backend.algorithms.dijkstra import shortest_distances
from backend.matching import variants
from backend.matching.grid import GridIndex
from backend.models import Traveller
from backend.services.map_service import INFINITY, MapService
from backend.storage.map_files import read_map_files

HEADER = ["variant", "students", "drivers", "radius_m", "detour_m", "seed", "runs", "median_ms",
          "visited", "matches", "same_as_a", "setup_ms"]


def make_person(number, vertex):
    return Traveller(vertex, f"2099-CS-{number:04d}")


def simple(matches):
    """What must be equal between two variants: the order and every distance."""
    return [(m.student.registration_number, m.pickup_metres, m.to_uet_metres, m.detour_metres) for m in matches]


def measure(function, road_map, drivers, riders, radius, detour_limit, runs):
    """Return (median ms per driver, average visited, all matches)."""
    times = []
    for _ in range(runs):
        visited_total = 0
        answers = []
        start = time.perf_counter()
        for driver in drivers:
            matches, visited = function(road_map, driver, riders, radius, detour_limit)
            visited_total += visited
            answers.append(matches)
        times.append((time.perf_counter() - start) * 1000 / len(drivers))
    return statistics.median(times), visited_total / len(drivers), [simple(matches) for matches in answers]


def main():
    parser = argparse.ArgumentParser(description="Measure the six matching variants.")
    parser.add_argument("--students", type=int, nargs="+", default=[50, 200, 500])
    parser.add_argument("--drivers", type=int, default=10)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--radius", type=int, default=config.DEFAULT_RADIUS_METRES)
    parser.add_argument("--detour", type=int, default=config.DEFAULT_DETOUR_METRES)
    parser.add_argument("--seed", type=int, default=2026)
    options = parser.parse_args()

    print("Loading the map ...")
    service = MapService(read_map_files())
    road_map = service.road_map
    start = time.perf_counter()
    shortest_distances(road_map.reversed_graph, road_map.uet)
    reverse_ms = (time.perf_counter() - start) * 1000

    generator = random.Random(options.seed)
    usable = [v for v in range(len(road_map.junction_ids)) if road_map.to_uet[v] != INFINITY]
    drivers = [make_person(9000 + i, generator.choice(usable)) for i in range(options.drivers)]
    everyone = [make_person(i, generator.randrange(len(road_map.junction_ids)))
                for i in range(max(options.students))]
    functions = [("A", variants.match_a), ("B", variants.match_b), ("C0", variants.match_c0),
                 ("C1", variants.match_c1), ("C2", variants.match_c2), ("D", variants.match_d)]
    rows = []
    for size in options.students:
        riders = everyone[:size]
        start = time.perf_counter()
        road_map.grid = GridIndex()
        for rider in riders:
            road_map.grid.add(rider, *service.position(rider.vertex))
        grid_ms = (time.perf_counter() - start) * 1000
        reference = None
        for name, function in functions:
            median, visited, answers = measure(function, road_map, drivers, riders, options.radius,
                                               options.detour, options.runs)
            if name == "A":
                reference = answers
            setup = 0 if name == "A" else reverse_ms + (grid_ms if name == "D" else 0)
            rows.append([name, size, options.drivers, options.radius, options.detour, options.seed, options.runs,
                         f"{median:.2f}", f"{visited:.0f}", sum(len(answer) for answer in answers),
                         "Yes" if answers == reference else "No", f"{setup:.2f}"])
            print(f"{size} riders, variant {name}: {median:.2f} ms, {visited:.0f} junctions, "
                  f"same as A: {rows[-1][-2]}", flush=True)
    path = config.DATA_FOLDER / "benchmark.csv"
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(HEADER)
        writer.writerows(rows)
    print(f"Saved {path}")


if __name__ == "__main__":
    main()
