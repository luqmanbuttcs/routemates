# RouteMates: addendum to the project proposal

Course: CSC-200L Data Structures and Algorithms (Lab), UET Lahore. Supervisor: Ms. Tazeem Haider.
Team: Muhammad Luqman Butt and Fareena Zafar. Date: 26 December 2026.
**Status: waiting for approval. These changes were not in the original proposal.**

## What we ask to change

| Part | Approved proposal | Requested |
| --- | --- | --- |
| Interface | Tkinter, with Matplotlib for the map | NiceGUI, a Python library for browser pages |
| Student records | SQLite | MySQL, with MySQL Connector/Python |
| Scope | One user searches for passengers | Three portals (Student, Driver, Admin) with login, cars, motorcycles and bookings |
| Use of AI | Not mentioned | We used an AI assistant to write code, also for the data structures and algorithms |

**Why NiceGUI.** The result of RouteMates is a route on a road map. NiceGUI shows a real, movable map, tables and
forms, and works on a phone. The interface is still written only in Python. NiceGUI creates the web page
for the browser by itself, so we do not write HTML, CSS or JavaScript.

**Why MySQL.** The same application should run on our laptop and online. MySQL is a database server that both can
use with the same table and the same code. The database stores accounts, rides and bookings. It does not calculate
routes or matches.

**Use of AI.** The guidelines say that students must implement core DSA concepts themselves. They do not mention AI
tools. The AI wrote the Python code from the course textbook, without library replacements, and with tests. We study every file and are
ready to explain it. We ask openly whether this is acceptable, and what we should write ourselves if it is not.

**One application, two places.** The laptop uses a local MySQL server. The online copy uses a separate MySQL
database. Only the settings differ. It needs no paid service.

## What does not change

- Python, and the main idea: find passengers with a small detour.
- The six data structures, as our project's own code: graph, linked list, min-heap, hash table, circular queue and stack.
- The algorithms, as our project's own code: BFS, Dijkstra and its versions, haversine, merge sort and binary search.
- The six variants A, B, C0, C1, C2 and D, the detour formula and the benchmark.
- No dict, set, heapq, deque or graph library in the core logic. Junctions, areas and grid cells are looked up in our own hash table.

If NiceGUI or MySQL is not accepted, the data structures and algorithms can stay as they are. Only the interface
and the storage file would need to be replaced.

## Message to send

> Assalam-o-Alaikum Ma'am,
>
> We are Luqman Butt and Fareena Zafar, working on RouteMates for the DSA final lab project. Our approved proposal
> says Tkinter for the interface and SQLite for storage. We would like your permission to use NiceGUI (a Python GUI
> library) and MySQL instead, so that we can show the routes on a real map and run the same application on our
> laptop and online. We also added logins for students, drivers and an admin, with seat bookings.
>
> All data structures and algorithms stay as proposed, with no built-in or library replacements. We also want to tell you that
> we used an AI assistant to write code, including the data structures and algorithms. We are studying every file so that
> we can explain it. The guidelines do not mention AI tools, so we want to ask before we submit.
>
> May we go ahead with NiceGUI and MySQL? And is this use of AI acceptable, or are there parts that we must write
> ourselves? A short addendum is attached.
>
> Thank you.
