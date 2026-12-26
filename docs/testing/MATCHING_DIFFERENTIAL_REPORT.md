# Differential report of the matching

Question: do the six variants A, B, C0, C1, C2 and D always give the same students, distances, detours and order, and is that answer right?

## Second answers

The right answer never comes from one of the variants themselves:

- **Floyd-Warshall**, written in the test, for all small maps.
- **NetworkX** (`single_source_dijkstra`) for random maps.
- **Numbers calculated by hand** for the first small map.

## What was compared

| Test | Size | Result |
| --- | --- | --- |
| Every map with 3 junctions: each of the 6 roads missing, 1 m or 2 m long; every Gate, every driver, 3 values of R, 3 of L | 729 maps, 51,759 questions, each for six variants | No difference |
| Random maps with random riders, R and L between 0 and 30 (Hypothesis, fixed seed) | 1,500 maps, each for six variants. Drivers without a road to Gate 3 are left out | No difference |
| Older random test with limits that are often exactly equal to a real distance | 150 maps for each variant, seeds 0 to 149 | No difference |
| R and L exactly at the values of a match, and 1 m less | 300 random maps | Kept, and left out |
| Larger R and L | 300 random maps | No match is ever lost |
| Place, time, limits, offer state, driver state and vehicle through the real services and MySQL | 1,200 combinations | Page of the Driver, page of the Student and booking agree |
| Real map, 50, 200 and 500 students, 10 drivers | [benchmark.csv](../../backend/data/benchmark.csv) | All variants equal A |
| Real map, 5,000 students, 10 drivers, without A | [performance.json](evidence/performance.json) | See [PERFORMANCE_REPORT.md](PERFORMANCE_REPORT.md) |
| Matching Lab in Chrome and Edge | One real offer | Six times "Yes" |

## Rounding

Road lengths are whole metres. A road can therefore be up to half a metre shorter than the straight line between its ends. C0 and D use the
straight line for a first choice, so they allow 10 m more than R. The exact road distance decides afterwards. One test uses a road that
was rounded down, and another checks that no road of the real map is shorter than the straight line by more than this.

## Repeat a case

Hypothesis prints the smallest map that fails, together with the variant. The older test prints seed, roads, driver, students, R and L.
No failure is open.
