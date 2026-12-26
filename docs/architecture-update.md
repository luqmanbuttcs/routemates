# Architecture

State of 26 December 2026. This page wins wherever a phase document still describes an older plan.

**Approval: pending.** The approved proposal names Tkinter and SQLite. See [proposal-addendum.md](proposal-addendum.md).

## System

RouteMates is one Python 3.14 application. The browser talks to NiceGUI. The pages call services. Services check
permission, use MySQL, and call our own algorithms.

```mermaid
flowchart LR
    S[Student] --> UI
    D[Driver] --> UI
    A[Admin] --> UI
    subgraph App["One Python process: main.py"]
        UI["ui/ pages (NiceGUI)<br>ui/session.py: portal guard"]
        SV["backend/services<br>accounts, vehicles, rides, admin"]
        MA["backend/services/matching.py<br>time window, free seat"]
        EN["backend/matching<br>variants A, B, C0, C1, C2, D"]
        CO["backend/core and algorithms<br>our own structures"]
        ST["backend/storage"]
        UI --> SV --> MA --> EN --> CO
        SV --> ST
    end
    ST --> DB[(MySQL)]
    CSV["backend/data<br>7,723 junctions"] --> CO
    UI -. map background .-> OSM[OpenStreetMap tiles]
```

- **MySQL is the only memory.** Offers, requests and bookings are read again for every page, so a restart loses nothing.
- **The road graph is loaded once** at the start. BFS and reverse Dijkstra from Gate 3 also run once.
- **The laptop and the online copy use the same code.** Only environment variables differ (`backend/config.py`).

## Where each data structure is used

| Structure | Real use |
| --- | --- |
| Graph | The roads of Lahore, and the same roads turned around |
| Linked list | The roads that leave a junction, the chains of the hash table, the people in a grid cell |
| Min-heap | The next closest junction in Dijkstra |
| Hash table | Junction id to graph number, area name to position, and the cells of the grid |
| Circular queue | The junctions that wait in BFS |
| Stack | Turns a route around: Dijkstra finds its roads from the end to the start |
| Merge sort | Ranks passengers for a driver, and rides for a student |
| Binary search | The detour slider on the driver's offer page |

## Database

The tables are created by the numbered files in `backend/storage/migrations/`. The table `schema_migrations` remembers which
files have run.

```mermaid
erDiagram
    accounts ||--o{ sessions : "is signed in"
    accounts ||--o{ vehicles : owns
    accounts ||--o{ ride_offers : "publishes (driver)"
    accounts ||--o{ ride_requests : "makes (student)"
    accounts ||--o{ notifications : receives
    accounts ||--o{ audit_logs : "writes (admin)"
    vehicles ||--o{ ride_offers : "is used in"
    ride_offers ||--o{ bookings : has
    ride_requests ||--o{ bookings : has
    accounts {
        bigint id PK
        varchar email UK
        varchar password_hash
        varchar role "STUDENT, DRIVER, ADMIN"
        varchar status
        tinyint admin_slot UK "only one Admin"
    }
    vehicles {
        bigint id PK
        bigint driver_id FK
        varchar category "CAR, MOTORCYCLE"
        varchar registration_number
        int passenger_capacity
        varchar status
        bigint current_driver UK "one current vehicle"
    }
    ride_offers {
        bigint id PK
        bigint driver_id FK
        bigint vehicle_id FK
        bigint start_junction_id
        datetime departure_at
        int radius_m "R"
        int detour_m "L"
        int seats_offered
        int seats_available
        varchar status "ACTIVE, FULL, CANCELLED, COMPLETED"
    }
    ride_requests {
        bigint id PK
        bigint student_id FK
        bigint pickup_junction_id
        datetime departure_at
        varchar status "ACTIVE, BOOKED, CANCELLED, COMPLETED"
    }
    bookings {
        bigint id PK
        bigint offer_id FK
        bigint request_id FK
        bigint student_id FK
        varchar status
        int pickup_m
        int detour_m
        bigint open_student UK "one open booking per offer"
        bigint accepted_request UK "one seat per request"
    }
    sessions {
        char token_hash PK
        bigint account_id FK
        datetime expires_at
    }
    notifications {
        bigint id PK
        bigint account_id FK
        varchar message
    }
    audit_logs {
        bigint id PK
        bigint admin_id FK
        varchar action
        varchar reason
    }
```

A ninth table, `login_failures`, counts wrong logins. It has no foreign key, because the typed email may not exist.

MySQL itself refuses a second Admin, a motorcycle with two seats, more free seats than offered, a full offer with free seats,
a second open booking of one student in one offer, and the removal of a person who has rides.

## From a request to a match

```mermaid
flowchart TD
    A[Student chooses a place and a time] --> B[Snap to the nearest junction with a road to UET]
    B --> C[Save the request in MySQL]
    C --> D[Read open offers that leave within 30 minutes]
    D --> E{Free seat?}
    E -- no --> X[Skip the offer]
    E -- yes --> F["Dijkstra from the driver, limited by R and L"]
    F --> G{"pickup <= R and detour <= L?"}
    G -- no --> X
    G -- yes --> H[Keep the offer]
    H --> I[Merge sort: detour, pickup, offer number]
    I --> J[Show the ranked rides]
```

The driver's page works the other way round: variant D runs once from the driver and ranks all fitting students.

## Asking for and confirming a seat

```mermaid
flowchart TD
    A[Student asks for a seat] --> B[Lock the offer and the request]
    B --> C{Still open, a seat free, and the match still true?}
    C -- no --> R[Refuse and explain]
    C -- yes --> D[Booking PENDING, no seat taken yet]
    D --> E{Driver answers}
    E -- reject --> F[REJECTED]
    E -- accept --> G["SELECT the offer FOR UPDATE"]
    G --> H{seats_available > 0?}
    H -- no --> R
    H -- yes --> I[ACCEPTED, one seat less, request BOOKED]
    I --> J[Other open questions of this request are cancelled]
    J --> K{Seats now 0?}
    K -- yes --> L[Offer FULL]
    I --> M[Cancelled later: the seat comes back and the offer is ACTIVE]
    I --> N[Driver completes the ride after departure: COMPLETED]
```

Every change locks in the same order: offer, request, booking. When MySQL still finds a deadlock, it undoes one side, and the
service runs that side again.

## Security

| Danger | Protection |
| --- | --- |
| Stolen database | Passwords are Argon2id hashes. MySQL holds only the SHA-256 value of a session token. The token itself is only in the signed cookie of the browser, which scripts cannot read. It is new at every login |
| Somebody types an address of another portal | `PortalGuard` checks the session and the role before every page |
| A changed id, or a page left open after a suspension | The session is checked before every button action, and every service reads the account and the owner again inside its transaction |
| SQL injection | Values are always `%s` parameters |
| Script in a name | NiceGUI shows labels as text. Map labels are escaped |
| Guessing passwords | 5 wrong logins per email and 30 per address in 15 minutes. The same answer for an unknown email and a wrong password |
| A page fails | The visitor sees a plain message. The details are only in the log of the server, which names accounts by number and holds no email, password or token |
| Two people take the last seat | Row locks and a CHECK rule in MySQL |
| The Admin does something wrong | A reason is needed for hard steps, and each step is in `audit_logs`. The website cannot change that table |

What this does not cover: anybody who controls the server or the MySQL account can change everything. Somebody who knows an email
can block its login for 15 minutes. The address limit trusts the proxy header that `CLIENT_IP_HEADER` names. No outside
expert has tested the application.

## Road map

Exported once from OpenStreetMap with OSMnx on 26 December 2026.

| Export tried | Junctions | One-direction roads | Note |
| --- | --- | --- | --- |
| `--roads all --distance 8000` | 48,155 | 125,412 | Includes small streets, but leaves out Johar Town and Model Town |
| `--roads main --distance 15000` | 8,046 | 16,203 | Reaches both. **Chosen** |

After the roads not connected to UET were dropped, and Gate 3 was added, 7,723 junctions and 15,814 one-direction roads are left. From 149
junctions no road leads to UET, and nobody can start there.

**Gate 3 is a junction of its own** at 31.57697, 74.35668 (position from Luqman), 26 m from the middle of the road. It lies on the eastbound side
of G.T. Road. The first export used the next junction, 179 m further on, and routes from the east could reach it without passing the gate.
Now `place_gate.py` cuts the road beside the gate, and a test checks that every route arrives on the right side.

A place is attached to the nearest junction of a larger road. In a sample of 2,000 small-street junctions that was 168 m away in the
middle case, and 385 m or less for nine of ten.

## What changed since the first plan

| Older plan | Now |
| --- | --- |
| Flask, HTML, CSS and JavaScript | NiceGUI pages in Python |
| SQLite | MySQL |
| PythonAnywhere | Railway, prepared but not deployed |
| One shared list of students, a request queue and undo | Accounts with three roles, offers, requests and bookings |
| Python 3.12 | Python 3.14.11 |

The first version without accounts is in the Git history up to commit `2d23772`.
