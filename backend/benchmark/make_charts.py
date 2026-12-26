"""Draw the two report charts from backend/data/benchmark.csv.

    .venv\\Scripts\\python -m pip install matplotlib        (once, on the laptop only)
    .venv\\Scripts\\python -m backend.benchmark.make_charts
"""
import csv

import matplotlib
matplotlib.use("Agg")   # save pictures without opening a window
import matplotlib.pyplot as plt

from backend import config

FOLDER = config.DATA_FOLDER.parent.parent / "docs" / "images"
INK, SOFT_INK, GRID = "#191919", "#666666", "#e7e7e7"
STYLES = [("A", "#257de0", "o"), ("B", "#f47230", "s"), ("C0", "#00b894", "^"),
          ("C1", "#f2a600", "D"), ("C2", "#ee7fac", "v"), ("D", "#008a17", "P")]


def draw(rows, column, title, axis_title, file_name, decimals):
    """One line per variant. The axis is logarithmic, because A is thousands of times larger."""
    figure, axis = plt.subplots(figsize=(8, 5), dpi=200)
    labels = []
    for name, colour, marker in STYLES:
        chosen = [row for row in rows if row["variant"] == name]
        sizes = [int(row["students"]) for row in chosen]
        values = [float(row[column]) for row in chosen]
        axis.plot(sizes, values, color=colour, marker=marker, markersize=8, linewidth=2,
                  markeredgecolor="white", markeredgewidth=1, label=name)
        labels.append((values[-1], name))
    axis.set_yscale("log")
    axis.set_xlim(20, 640)
    axis.set_xticks(sizes)
    low, high = axis.get_ylim()
    axis.set_ylim(low / 1.5, high * 1.5)
    axis.set_title(title, loc="left", color=INK, fontsize=13, pad=34)
    axis.set_xlabel("Students checked for each driver", color=SOFT_INK)
    axis.set_ylabel(axis_title + ", logarithmic scale", color=SOFT_INK)
    axis.grid(axis="y", color=GRID, linewidth=0.8)
    axis.set_axisbelow(True)
    axis.minorticks_off()
    axis.tick_params(colors=SOFT_INK, length=0)
    for side in ("top", "right", "left"):
        axis.spines[side].set_visible(False)
    axis.spines["bottom"].set_color("#c2c2c2")
    axis.legend(ncol=6, frameon=False, loc="lower left", bbox_to_anchor=(-0.01, 1.0), labelcolor=INK)
    label_ends(axis, labels, decimals)
    figure.tight_layout()
    FOLDER.mkdir(parents=True, exist_ok=True)
    figure.savefig(FOLDER / file_name)
    plt.close(figure)
    print("Saved", FOLDER / file_name)


def label_ends(axis, labels, decimals):
    """Write each last value beside its line. Lines that lie close together share one label."""
    labels = sorted(labels)
    groups = [[labels[0]]]
    for value, name in labels[1:]:
        if value < groups[-1][-1][0] * 1.6:
            groups[-1].append((value, name))
        else:
            groups.append([(value, name)])
    for group in groups:
        lines = [f"{name}: {value:,.{decimals}f}" for value, name in reversed(group)]
        middle = (group[0][0] * group[-1][0]) ** 0.5
        axis.annotate("\n".join(lines), (500, middle), xytext=(12, 0), textcoords="offset points",
                      va="center", color=INK, fontsize=9)


def main():
    with open(config.DATA_FOLDER / "benchmark.csv", newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    draw(rows, "median_ms", "Time to find the matches of one driver", "Milliseconds", "benchmark-time.png", 1)
    draw(rows, "visited", "Junctions visited for one driver", "Junctions", "benchmark-visited.png", 0)


if __name__ == "__main__":
    main()
