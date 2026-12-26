# DSA guide: sources, explanations and viva preparation

The Python code in `backend/core/`, `backend/algorithms/` and `backend/matching/` was written by an AI assistant on
26 December 2026, at Luqman's request. Read each file next to this guide until you can explain it without notes.

## 1. Research record

**Textbook:** Cormen, Leiserson, Rivest, Stein, *Introduction to Algorithms*, 4th edition. "Page" is the page of the PDF file.

**Coder Army:** the lessons are in Hindi and use C++. The AI assistant did not watch the videos. It read parts of YouTube's automatic
Hindi transcripts, which contain mistakes. The column "Part read" shows exactly which parts. Nothing was copied from their code.

| Concept | Textbook | Coder Army video | Part read | Technique learned |
| --- | --- | --- | --- | --- |
| Linked list | 10.2, pages 352-355 | [Lecture 78: insertion](https://www.youtube.com/watch?v=CE150x4w0bo&t=2019s) and [Lecture 79: deletion](https://www.youtube.com/watch?v=tLeSDFqch3I&t=2257s) | 33:39-36:30 and 37:37-47:50 | Insert at the head. Delete with a previous and a current reference; the first node is the special case |
| Stack | 10.1, page 348 | [Lecture 89](https://www.youtube.com/watch?v=ZOS1fKa_WUY&t=3390s) | 56:30-59:30 and 1:01:10-1:03:30 | With a singly linked list the top must be the head, otherwise pop has to walk the whole list |
| Circular queue | 10.1, pages 349-350 | [Lecture 96](https://www.youtube.com/watch?v=Ah-ZDJf9QW0&t=3138s) | 52:18-1:03:30 | Treat the array as a circle with `% size`, so freed places are used again without shifting |
| Hash table | 11.2, page 375; 11.3, pages 381-383 | [Hashing](https://www.youtube.com/watch?v=TLk7_Ia3rzQ&t=964s) | 16:04-19:30 and 43:00-46:30 | Chaining, new entry at the head, load factor, double the table when it is too full |
| Min-heap | 6.1, 6.2, 6.5, pages 231-248 | [Heap](https://www.youtube.com/watch?v=ilz-VZBz5Vg&t=1680s) | 28:00-30:30 and 51:30-55:00 | Parent is (i - 1) / 2. To delete the root, move the last item there and let it sink |
| Graph | 20.1, pages 719-722 | [Graph representation](https://www.youtube.com/watch?v=bxbrUGvBCnY&t=1530s) | 25:30-28:30 and 35:31-37:30 | An adjacency list stores only roads that exist: O(V + E) space |
| BFS | 20.2, page 726 | [BFS and DFS](https://www.youtube.com/watch?v=Vtu7qgF0ksw&t=2296s) | 38:16-41:30 | Mark a vertex when it enters the queue. The same code works for one-way roads |
| Dijkstra | 22.3, page 805; relaxing 22.1, page 792 | [Dijkstra](https://www.youtube.com/watch?v=lUXl7GnH9xk&t=3291s), method 2 | 54:51-1:01:00 and 1:09:09-1:18:30 | Push (distance, vertex) pairs; a vertex can be in the heap twice; ignore it the second time |
| Path | 20.2, page 734 (PRINT-PATH) | None studied | | The book prints the path with recursion. We use our stack for the same effect |
| Merge sort | 2.3, pages 67-70 | [Lecture 59](https://www.youtube.com/watch?v=86HOPLCgc00&t=1455s) | Selected lines, 24:15-44:24 | Divide until one item is left, merge into a temporary array, then copy what remains |
| Binary search | Exercise 2.3-6, page 78 | [Lecture 22](https://www.youtube.com/watch?v=0Hwpzd-bSck&t=100s) and [Lecture 23](https://www.youtube.com/watch?v=740PMblqK6o&t=422s) | Selected lines, 1:40-10:59 and 2:10-12:31 | Data must be sorted. After a hit, keep searching on one side to find a border |
| Complexity | Chapters 2 and 3 | [Lecture 18](https://www.youtube.com/watch?v=hUdqNPhXOh4) | Selected lines only | Best, average and worst case; ignore constants |
| Haversine | Not in the sections we used | None studied | | Standard formula |
| Limits R and L, early stop | Our own; built on 22.3 and the triangle inequality (Lemma 22.10, section 22.5, page 821) | None studied | | |
| Grid index | Our own; a use of the hash table | None studied | | |

### Where the sources and RouteMates differ

| Topic | Book | Coder Army | RouteMates and why |
| --- | --- | --- | --- |
| Lists | Doubly linked | Singly first | Singly, as in the proposal. We only add at the head and walk forward |
| Stack | Fixed array | Array and linked list | Linked list, so a long route cannot overflow it |
| Queue full or empty | Head and tail | `(rear + 1) % size == front`, and -1 for empty | Front and count: the two cases can never look alike. It also grows |
| Heap | Max-heap, arrays start at 1 | Max-heap, starts at 0 | Min-heap, starts at 0 |
| Dijkstra queue | DECREASE-KEY | Second entry, old one ignored | Second entry. The heap needs only push and pop |

## 2. The code, one part at a time

Tests are in `backend/tests/dsa/`. Section 4 has the results.

### Linked list (`core/linked_list.py`)

**How it works.** A `Node` holds a value and a reference to the next node. The list stores only the head and the size. `remove`
walks with `before` and `current`. At the match, `before.next` jumps over it. If `before` is None, the head moves instead.

**Dry run.** 1 → 2 → 3, remove 2: before None, current 1, no match. Then before 1, current 2, match: 1's next becomes 3. Result 1 → 3.

**Complexity.** Add first O(1). Find and remove: best O(1) at the head, average and worst O(n). Space O(n).

**Tested.** Remove first, middle, last, only node, one of two equal values, nothing found.

### Stack (`core/stack.py`)

**How it works.** The top is the head of a linked list. Push adds there and pop removes there.

**Dry run.** Push 1, 2, 3: the list is 3 → 2 → 1. Pop gives 3 and leaves 2 → 1.

**Where it is used.** `build_path` walks from the target back to the start and pushes every road. Popping them gives the roads in driving order.

**Complexity.** Push, pop and peek are O(1) in every case. Space O(n).

**Tested.** Order, peek does not remove, error when empty, use after becoming empty.

### Circular queue (`core/circular_queue.py`)

**How it works.** The back is `(front + count) % size`. Dequeue moves front one place, also with `%`. A full queue is copied, in
queue order, to an array twice as long.

**Dry run with 4 places.**

| Operation | Array | front | count |
| --- | --- | --- | --- |
| enqueue 1, 2, 3 | 1 2 3 _ | 0 | 3 |
| dequeue twice | _ _ 3 _ | 2 | 1 |
| enqueue 4 | _ _ 3 4 | 2 | 2 |
| enqueue 5, 6 | 5 6 3 4 | 2 | 4, full |
| enqueue 7 | 3 4 5 6 7 _ _ _ | 0 | 5, grew first |

**Complexity.** Dequeue O(1). Enqueue O(1), only O(n) when it grows; spread over all calls it is O(1) amortised. Space O(n).

**Tested.** Order, wrapping, growing after wrapping, error when empty.

### Hash table (`core/hash_table.py`)

**How it works.** `key_to_number` turns a text into a number: multiply by 31 and add each character's code. The bucket is that number
mod the number of buckets. Each bucket is a linked list of entries. `put` first looks for the key, so a key is stored once. With more
than two entries per bucket on average, the buckets double and every entry is placed again.

**Dry run with 4 buckets.** Put 5, 9, 2, then 5 with a new value. 5 mod 4 = 1 and 9 mod 4 = 1, so bucket 1 holds 9 → 5. Bucket 2 holds
2. The last put changes the value of 5. The size is 3.

**Complexity.** Put, get and remove: best and average O(1), worst O(n) when all keys share one bucket. Space O(n + buckets).

**Tested.** Collisions with one bucket, replace, remove, text, number and grid keys, and 3,000 random operations compared with a dict.

### Min-heap (`core/min_heap.py`)

**How it works.** A tree stored in an array: children of i at 2i + 1 and 2i + 2. Push adds at the end and rises while the parent is
larger. Pop takes the root, moves the last item there, and lets it sink below its smaller child.

**Dry run.** Push 4, 2, 5, 1. After each push: `4`, `2 4`, `2 4 5`, `1 2 5 4`. Pop gives 1, 4 moves to the root and sinks: `2 4 5`.

**Complexity.** Push: best O(1), worst O(log n). Pop O(log n), because one path of the tree is walked. Space O(n).

**Tested.** Empty, one item, equal keys, mixed operations, 1,000 random keys.

### Graph (`core/graph.py`)

**How it works.** One linked list per junction with (neighbour, metres, road number). A two-way road is two edges. `reversed()` is the
transpose of the book: every road is turned around.

**Dry run.** Add 0 → 1 with 50 m. Junction 0 lists 1, and junction 1 lists nothing. In the reversed graph, 1 lists 0.

**Complexity.** Add O(1). All neighbours of v: O(degree of v). Reverse O(V + E). Space O(V + E); a matrix would need V², about 60 million cells for our map.

**Tested.** One-way roads, two roads between the same junctions, empty graph, negative length refused.

### BFS (`algorithms/bfs.py`)

**How it works.** Start at UET on the reversed graph. Take a junction from the queue and add its unmarked neighbours. All marked junctions can
drive to UET.

**Dry run on the first small map.** Start: 4. Its reversed roads lead to 0, 1, 2, 3 and 5, and all are marked. Nothing leads to 6, so 6 stays False.

**Complexity.** O(V + E): each junction enters the queue once and each road is looked at once. Space O(V).

**Tested.** Both small maps, one junction, 30 random maps against NetworkX, and the real map.

### Dijkstra, reverse Dijkstra and the path (`algorithms/dijkstra.py`)

**How it works.** The heap always gives the closest junction that is not settled. Its distance is final, because no road has a negative
length. Then each road from it is relaxed: if going through here is shorter, store it and push it. Reverse Dijkstra is the same function on
the reversed graph from UET. `previous` remembers junction and road. `build_path` follows it backwards, pushes each road on the stack, and pops them in
driving order.

**Dry run on the first small map from junction 0.**

| Taken out | Distance | What happens |
| --- | --- | --- |
| 0 | 0 | Pushes 4 at 14000, 1 at 2000, 2 at 3100, 3 at 1500, 5 at 3500, 6 at 1000 |
| 6 | 1000 | No roads leave it |
| 3, 1, 2, 5 | 1500, 2000, 3100, 3500 | UET through them is 15900, 14800, 15200, 16900. None is better than 14000 |
| 4 | 14000 | UET is settled. 7 junctions visited |

**An old entry.** Roads 0→2 (10), 0→1 (1), 1→2 (1). Junction 2 enters at 10 and again at 2. It is settled at 2, and the entry with 10 is skipped.

**Limits.** With R = 4000 the search stops when 14000 comes out, after 6 junctions. With L = 2000 as well, junction 5 is settled but not
continued: 3500 + 13400 - 14000 = 2900. The early stop of D waits until every listed junction is **settled**, not only seen.

**Complexity.** O((V + E) log V), because each road causes at most one push. Space O(V + E). The limits do not change the worst case, but
usually far fewer junctions are visited. Creating the arrays is always O(V).

**Tested.** Hand-calculated maps, old entries, zero lengths, loops, each limit, and 30 random maps against NetworkX with every path walked.

### Haversine (`algorithms/haversine.py`)

**How it works.** It gives the shortest line over a sphere with radius 6,371,009 m. C0 uses it as a lower limit for every road.

**Dry run.** One degree of latitude: 6371009 × π / 180 = 111,195 m. The same point twice gives 0.

**Complexity.** O(1) time and space. **Tested.** Known distances and both directions.

### Merge sort (`algorithms/merge_sort.py`)

**How it works.** Split in the middle until one item is left, then merge sorted halves. `<=` takes the left item when keys are equal, so it is stable.

**Dry run.** 1900, 800, 1200 → (1900, 800) and (1200) → (800, 1900) and (1200) → 800, 1200, 1900.

**Complexity.** Best, average and worst O(k log k): log k levels with k work each. Space O(k).

**Tested.** Empty, one, equal, sorted, backwards, stability, 1,000 random values.

### Binary search (`algorithms/binary_search.py`)

**How it works.** It finds how many sorted matches have a detour up to the slider's value. If the middle is within the limit, look right, else left.

**Dry run.** 800, 1200, 1900 with limit 1500: middle 1200 fits, first becomes 2. Middle 1900 does not, last becomes 1. first is 2, so 2 matches.

**Complexity.** O(log k), also in the best case, because it always searches for the border. Space O(1).

**Tested.** Empty, equal values, limits below, on, between and above the values.

### Detour, ranking and the grid (`matching/`)

**Detour.** dist(d, p) + dist(p, UET) - dist(d, UET). For Sara: 2000 + 12800 - 14000 = 800.

**Ranking.** Merge sort by detour, then pickup, then registration number.

**Grid.** The map is divided into cells of about 1 km. A hash table maps (row, column) to a linked list of riders. `near` reads all cells that
touch the circle, and never cells outside the used rows and columns. Adding is O(1) on average.

### The six variants (`matching/variants.py`)

n is the number of riders and k the number of matches. Everyone also pays O(k log k) for ranking.

| Variant | Idea | Worst case for one driver | Visited on the first map (R 4000, L 2000) |
| --- | --- | --- | --- |
| A | Dijkstra from the driver and from every rider | O(n (V + E) log V) | The reference |
| B | Uses the one reverse Dijkstra from UET | O((V + E) log V + n) | 7 |
| C0 | Drops riders beyond R in a straight line first | Same as B | 7 |
| C1 | Stops at R | Same as B, usually far less | 6 |
| C2 | Does not continue where the detour is above L | Same as C1, usually less | 6 |
| D | Lists riders from the grid and stops when all are settled | Same as C2, usually less | At most C2 |

## 3. Questions you may be asked

1. **Why is the graph reversed for UET?** One search backwards from UET gives every junction's distance to UET, also with one-way roads.
2. **Why can the search stop at R?** The heap gives distances in rising order, so all later ones are larger.
3. **Why does C2 lose nobody?** Going x → p → UET is never shorter than x → UET. So p's detour is at least x's.
4. **Why is the straight line safe in C0?** No road is shorter. A rider beyond R by air is beyond R by road.
5. **Why wait until a junction is settled?** A junction that was only seen can still get a shorter distance.
6. **Why not DECREASE-KEY?** It must know where each junction is in the heap. A second entry is simpler, and the complexity stays the same.
7. **Where is the hash table used?** Finding the graph number of a junction id, the position of an area, and the people in a grid cell. MySQL finds
   accounts and bookings with its own indexes, because they must be safe and shared.
8. **Is the departure time part of the algorithm?** No. The application first keeps the requests that leave within 30 minutes and offers with a free seat.
   Then the algorithm looks only at roads.
9. **Which Python shortcuts did you avoid?** dict, set, heapq, deque, bisect, sorted, sort and hash. `test_course_rules.py` checks this.
10. **Why is `list.pop()` allowed in the heap?** It only shortens the array by one place. The heap order is made by our own code.
11. **Did you use AI?** Yes. Say which parts, and show that you can explain them.

## 4. Checked results on 26 December 2026

| Test | Expected | Result |
| --- | --- | --- |
| `pytest backend/tests/dsa` | Everything passes, nothing skipped | 230 passed |
| Hand-calculated cases D1-D11 and D13-D18, all six variants | The answers in Phase 6 and 7 | Correct |
| 150 random maps, all six variants | Same ranked list as NetworkX | Correct |
| Real Lahore map: BFS and reverse Dijkstra | Same as NetworkX for all 7,722 junctions of the first export | Correct |
| Real Lahore map: 21 drivers, 96 made-up riders, 4 pairs of limits (84 cases, 632 matches), B to D | Same ranked list as NetworkX | Correct |
| Real Lahore map: variant A | Same ranked list as NetworkX | Correct. Checked in 1 case only, because one run takes about 8 seconds |

| Final map of Lahore: the distance of all 7,723 junctions to Gate 3 | Same as NetworkX | Correct |
| 1,500 more random maps, and all 729 maps with 3 junctions, all six variants | Same ranked list as NetworkX and Floyd-Warshall | Correct |
| 289 small mistakes put into copies of the DSA code | The tests notice them | 263 noticed. The other 26 do not change any answer, see [the DSA test report](testing/DSA_TEST_REPORT.md) |

These are checks, not the benchmark. The benchmark numbers for the report come from `backend.benchmark.run_benchmark`.

## 5. Practise

Break something on purpose, say which test will fail, then run it and undo the change:

- In `merge_sort.py`, change `<=` to `<` in `merge`.
- In `dijkstra.py`, remove the check for settled junctions.
- In `circular_queue.py`, set `self.front` to 1 instead of 0 in `grow`.

```
.venv\Scripts\python -m pytest backend/tests/dsa
```
