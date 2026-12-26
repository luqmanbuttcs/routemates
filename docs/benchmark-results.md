# Benchmark results

Measured on 26 December 2026 with `backend.benchmark.run_benchmark`, on the final road map (7,723 junctions, destination Gate 3).
Laptop with an Intel Core i7-8550U, plugged in, Windows 10, Python 3.14.11. The students are made up and stand at random junctions.

Settings: 10 drivers, R = 4 km, L = 2 km, seed 2026, median of 3 runs. The numbers are averages for one driver. All six variants found
the same matches in the same order: 11 with 50 students, 31 with 200 and 79 with 500, for the 10 drivers together.

| Variant | Time 50 (ms) | Time 200 (ms) | Time 500 (ms) | Visited 50 | Visited 200 | Visited 500 |
| --- | --- | --- | --- | --- | --- | --- |
| A | 4,552.56 | 16,793.02 | 41,922.20 | 386,073 | 1,491,353 | 3,716,950 |
| B | 85.23 | 84.90 | 78.52 | 7,570 | 7,570 | 7,570 |
| C0 | 83.62 | 85.82 | 78.93 | 7,570 | 7,570 | 7,570 |
| C1 | 2.33 | 2.33 | 2.35 | 249 | 249 | 249 |
| C2 | 1.17 | 1.18 | 1.17 | 145 | 145 | 145 |
| D | 1.83 | 1.83 | 1.67 | 145 | 145 | 145 |

One-time setup, not included above: 111 ms for the reverse Dijkstra (B to D), and 1 to 4 ms more for the grid of D.

![Time](images/benchmark-time.png)

A becomes about 9 times slower from 50 to 500 students. The others hardly change. The vertical axis is logarithmic: each line up is 10 times more.

![Visited junctions](images/benchmark-visited.png)

A visits 3.7 million junctions for one driver, because it searches again for every student. B and C0 have the same line, and so do C2 and D.

## What the numbers mean

**Why does A grow and the others not?** A runs one Dijkstra for the driver and one for each student. B to D run one search from the driver and
read the distance to UET from the saved reverse Dijkstra.

**Why is C0 not better than B?** C0 removes students who are too far in a straight line, but then still searches the whole map. It only saves
the search when no student is left. With R = 2 km and 50 students that happened for some drivers: 6,056 junctions instead of 7,570.

**Why are C1 and C2 so fast?** C1 stops at R. C2 also stops following roads whose detour is already above L. C2 visits 52 times fewer
junctions than B.

**Why is D not faster than C2 here?** D asks the grid for nearby students and stops when all are settled. With these limits there was almost
always a student near the edge of the search, so it could not stop earlier, and reading the grid costs a little time. We report this as
measured. D is not the fastest variant in this test.

**When does D stop earlier?** With few students and a small R. With R = 2 km and 50 students, D visited 51 junctions and C2 visited 60. With
500 students both visited 60.

**What if R is larger?** A separate check with 500 students, L = 2 km, the same drivers and seed. A was not run here. B to D agreed with each other.

| R | C1 visited | C2 visited | D visited | C1 (ms) | C2 (ms) | D (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| 2 km | 66 | 60 | 60 | 0.7 | 0.7 | 1.0 |
| 4 km | 249 | 145 | 145 | 2.5 | 1.3 | 1.9 |
| 8 km | 1,105 | 344 | 344 | 12.3 | 3.4 | 4.1 |
| 16 km | 4,042 | 655 | 655 | 48.3 | 6.9 | 9.4 |

C1 grows quickly, because only R limits it. C2 and D grow slowly, because L still removes most roads.

## The first run

An earlier run on the same day used Python 3.12 and the first map export (7,722 junctions, another destination point). Its numbers are kept in
[benchmark-preliminary.csv](benchmark-preliminary.csv). The order of the variants was the same, but D was slower than C1 for 500 students
there (2.36 against 2.16 ms). Only the table above belongs to the final application.

## Limits of this test

- Times of 1 to 3 ms change from run to run: C2 with 500 students took 1.17 ms in this run and 1.97 ms in the first one. Compare C1, C2 and D by
  visited junctions, which are the same in every run.
- Other programs may have run on the laptop at the same time, so the times are not from a guaranteed idle computer.
- Ten drivers at random junctions are a small sample. Other drivers give other numbers.

## Repeat it

```
.venv\Scripts\python -m backend.benchmark.run_benchmark
.venv\Scripts\python -m backend.benchmark.make_charts
```

The first command takes about half an hour and replaces `backend/data/benchmark.csv`. The second needs Matplotlib.
