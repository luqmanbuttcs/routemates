# DSA test report

Tested are the files that the application really uses: `backend/core`, `backend/algorithms` and `backend/matching`. No test replaces them with
something else. NetworkX, Python lists and dicts are used only in the tests, to have a second answer.

## What was tested

| Part | Tests |
| --- | --- |
| Linked list, hash table, circular queue, stack, min-heap | Empty, one, many, equal values, growing, collisions with all keys in one bucket, wrong use. Random steps compared with a Python list or dict after every step |
| Graph | Empty, one-way, parallel and turned roads, wrong junctions, negative lengths |
| BFS, Dijkstra, path | Lines, trees, circles, separate pieces, equal ways, length 0. Random maps compared with NetworkX |
| Real map of Lahore | The distance to Gate 3 of all 7,723 junctions, and all distances from 5 random starts, equal NetworkX |
| Radius, detour limit and early stop | Exactly on the limit, 1 m below and above. The number of visited junctions is checked too |
| Merge sort, binary search | Borders, equal values, stable order, 20,000 values, a range of 10 million for the search |
| Straight-line distance | Known distances, poles, 180 degrees, opposite points |
| Course rules | A test reads the syntax tree of each graded file: no dict, set, heapq, deque, bisect, sorted, sort, hash or graph library |

The random tests use fixed seeds. A run is always the same: 300 examples for each property, and 1,500 for the comparison of the variants.

## Small mistakes on purpose

`mutation.py dsa` changes one thing at a time in a temporary copy, such as `<` to `<=` or 1 to 2, and runs the DSA tests. 289 mistakes
were tried. In the first round 249 were noticed. We then wrote 15 more tests, for example for the exact number of visited junctions and for the
rounding margin of variant D. Now **263 of 289** are noticed ([list](evidence/mutation-dsa.csv)). The other 26 were looked at one by one:

| Kind | Number | Why no test can or should fail |
| --- | --- | --- |
| Other constants of the hash function or first sizes (16, 31, 7, 2147483647) | 7 | Every key is still found. Only the buckets differ |
| Which of two equal keys in the heap comes first | 2 | Both answers are right |
| An own error message replaced by the error that Python gives in the next line | 2 | It is still an error of the same kind |
| Size, middle and search angle of the grid | 10 | The grid only makes a shortlist. It becomes larger, and the answer is the same |
| Guard against rounding in the straight-line distance | 1 | The rounding error did not appear with any tried value |
| `len - 1` to `len + 1` in merge sort | 1 | Python slices stop at the end of the list by themselves |
| Unreachable students and the safety margin of 10 m in the shortlist of C0 and D | 3 | The exact check of R and L afterwards gives the same result. The margin is much larger than the real rounding error |

The copies are deleted afterwards. The three folders are the same as in the commit, which was checked with Git.

## Not covered by the course books

Haversine and the grid are in neither the textbook nor the lessons. See the [study guide](../dsa-study-guide.md).
