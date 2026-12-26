# RouteMates Phase 8: Deployment on Railway

Rewritten Dec 26, 2026 for the version with three portals. The older PythonAnywhere version is in the Git history.

## What this phase covers

### Objective

Put the same application online for free, with its own MySQL database. **Nothing is deployed yet.**

Start only when `main.py` works on the laptop and all tests pass.

## 1. Free plan limits

Checked in the Railway documentation on Dec 26, 2026. Check again just before you deploy:
[Free plan](https://docs.railway.com/pricing/free-plan), [volumes](https://docs.railway.com/volumes/reference), [MySQL](https://docs.railway.com/databases/mysql).

| Limit | What it means for RouteMates |
| --- | --- |
| $0 a month with $5 of usage, no card needed | When the $5 is used up, the services stop until the next cycle |
| 1 project, up to 3 services | We use 2: the application and MySQL |
| Up to 1 vCPU and 0.5 GB of memory for each service | Watch the memory of both services on the Metrics page |
| One 0.5 GB volume | It belongs to MySQL. The application needs none |
| Services sleep after 5 to 10 minutes without outgoing traffic | The first visit afterwards is slow. An open browser tab keeps the application awake |

**Never add a card, choose a paid plan, or buy a domain.** If Railway asks for payment, stop.

## 2. Files that Railway uses

| File | Purpose |
| --- | --- |
| `requirements.txt` | The four packages to install. No OSMnx, networkx or pytest |
| `.python-version` | Python 3.14.11 |
| `Procfile` | The start command, `python main.py` |

`railway.json` is not used, because Railway no longer accepts it for new services.

## 3. Steps

1. Push the finished code to GitHub.
2. On [railway.com](https://railway.com), create a project on the Free plan.
3. Add **MySQL** from the database list. Open its settings and check that a volume is attached. Without one, all accounts and rides disappear.
4. Do not turn on Public Access for MySQL.
5. Railway's MySQL gives you the root user. Do not run the application with it. Turn on Public Access for a few minutes, connect with MySQL
   Workbench, run these lines with your own long password, and turn Public Access off again. `railway` is the usual database name, so check it.

```sql
CREATE USER 'routemates'@'%' IDENTIFIED BY '<long password>';
GRANT ALL PRIVILEGES ON railway.* TO 'routemates'@'%';
```

6. Add a service from the GitHub repository, and choose the branch.
7. In the application's Variables, add these. The names in `${{ }}` refer to the MySQL service, so check its real name:

```
APP_HOST=0.0.0.0
STORAGE_SECRET=<at least 32 random characters, only for the online copy>
COOKIE_SECURE=yes
CLIENT_IP_HEADER=X-Real-IP
MYSQLHOST=${{MySQL.MYSQLHOST}}
MYSQLPORT=${{MySQL.MYSQLPORT}}
MYSQLUSER=routemates
MYSQLPASSWORD=<the password from step 5>
MYSQLDATABASE=${{MySQL.MYSQLDATABASE}}
```

   Railway sets `PORT` by itself.
8. Under Networking, generate a free `up.railway.app` address.
9. Turn on Serverless (sleeping) if the plan does not do it already. Keep one replica.
10. Open the address. The tables are created at the first start.
11. Create the Admin once, from the laptop, while Public Access is on: set the five MYSQL variables in one terminal to the public values and run
    `.venv\Scripts\python -m backend.scripts.create_admin`. Close the terminal and turn Public Access off.
12. Check that `X-Real-IP` really holds the visitor's address: two different phones must not share one login limit. Leave the variable empty otherwise.

## 4. Online tests

| No. | Test | Expected | Actual | Result |
| --- | --- | --- | --- | --- |
| 1 | Open every page | No error, and the OpenStreetMap credit is visible |  |  |
| 2 | Register a made-up student and driver, approve both, publish an offer, book and accept | Same as on the laptop |  |  |
| 3 | Matching Lab with all six variants | "Same answer" is Yes everywhere |  |  |
| 4 | Redeploy the application | All accounts and rides are still there. People log in again |  |  |
| 5 | Wait 15 minutes with no tab open, then open the page | It wakes up and shows the landing page |  |  |
| 6 | Look at the memory of both services | Below 0.5 GB |  |  |
| 7 | Open `/.env` and `/main.py` | 404 for both |  |  |
| 8 | Open the page on a phone | The menu, the forms and the map work |  |  |

If the first page after a sleep shows a database message, press Try again. The database wakes when it is contacted.

## 5. Backup

On the laptop, with the local database:

```
.venv\Scripts\python -m backend.scripts.backup
```

For the online database, turn on Public Access for MySQL for a few minutes. Set the five MYSQL variables in one terminal to the public
values, run the same command there, and turn Public Access off again. Do not save those values in a file.

To bring everything back: `.venv\Scripts\python -m backend.scripts.backup --restore backups\<file>.json`. The database must be empty.

## 6. Known limits

- None of these steps has been tried on Railway yet. The Python version in particular must be available there.
- The email format does not prove who somebody is. The Admin decides, and until privacy rules exist, use made-up people only.
- The memory limit of 0.5 GB has not been tested with several visitors at once.
- The free service can stop when the monthly usage is spent. Record a video as a backup for the demonstration.
