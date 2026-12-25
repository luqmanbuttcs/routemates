# RouteMates Phase 8: Deployment

Dec 25, 2026 · @Luqman Butt

## Objective

Put RouteMates online at a free address, check that it works there, and hand in the complete project.

The example puts each part on a different service. RouteMates needs one service, because Flask sends out both the pages and the API answers, and SQLite is a file beside the code.

| Part of the example | RouteMates version |
| --- | --- |
| Frontend on Vercel | Flask serves `frontend/` from PythonAnywhere |
| Backend on Render, Railway or Workers | The same Flask app on PythonAnywhere |
| MongoDB Atlas | SQLite file on the PythonAnywhere disk |
| Domain and URLs | Free `yourusername.pythonanywhere.com` address |
| File storage, email, AI, Workers | Not needed |
| Environment variables | None, because there are no keys |

You can use Claude Code as your deployment helper: it may explain errors and fix the server setup, Flask, SQLite and page code. It must not write or change `core/`, `algorithms/` or `matching/`.

Start this phase only after the Phase 7 tests pass on your laptop.

## 1. Prepare the Project on the Laptop

Most deployment problems start here, so check each point before you open PythonAnywhere.

- [ ] All tests pass: run `.venv\Scripts\python -m pytest backend` in the main `routemates` folder.
- [ ] `USE_MOCK` is `false` in `frontend/js/api.js`. If it stays `true`, the online website shows sample data and looks as if it works.
- [ ] Pages call relative addresses such as `/api/students`, never `http://127.0.0.1:5000/...`.
- [ ] `app.run(...)` is only inside `if __name__ == "__main__":` at the bottom of `app.py`.
- [ ] The database table is created when the app starts if it does not exist. This code must be outside the `__main__` block, because PythonAnywhere never runs that block.
- [ ] File paths in `config.py` start from the location of the file, not from the folder you run it in.
- [ ] File and folder names match exactly, including capital letters. Windows ignores the difference, but the server runs Linux.
- [ ] `nodes.csv`, `edges.csv`, `map_info.csv`, `areas.csv` and `benchmark.csv` are committed to GitHub.
- [ ] `debug=True` appears nowhere in the code that runs online. Flask’s debugger lets a visitor run code.
- [ ] Starting the server on your laptop, with the map, BFS and reverse Dijkstra, takes only a few seconds. The free host can be slower. If the start is slow, use one of the smaller map choices in Phase 5 first.
- [ ] `.venv/` and the `.db` file are not on GitHub.
- [ ] The latest code is pushed.

Paths in `config.py` should look like this:

```python
from pathlib import Path

BACKEND = Path(__file__).resolve().parent
FRONTEND = BACKEND.parent / "frontend"
DATABASE = BACKEND / "data" / "routemates.db"
NODES_CSV = BACKEND / "data" / "nodes.csv"
EDGES_CSV = BACKEND / "data" / "edges.csv"
AREAS_CSV = BACKEND / "data" / "areas.csv"
MAP_INFO_CSV = BACKEND / "data" / "map_info.csv"   # holds uet_id, the UET junction
```

Then use `static_folder=str(FRONTEND)` in `app.py`.

**Final laptop test:** clone the repository into a new empty folder, install the requirements, and start it. If it works from a fresh copy, nothing important is missing from GitHub.

## 2. Deploy the Website on PythonAnywhere

Replace `yourusername` and `yourgithubname` everywhere below with your own names.

### A. Open your account

1. Log in to the free account you made in Phase 5. If you skipped that step, sign up at [pythonanywhere.com](https://www.pythonanywhere.com/).
2. Your username is the website address. For example, the username `routemates` gives `routemates.pythonanywhere.com`.
3. Do not add a card or upgrade. The [free account](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/) gives one web app and 512 MiB of disk, which is enough for this project.

### B. Copy the code

Open the **Consoles** page and start a **Bash** console:

```
git clone https://github.com/yourgithubname/routemates.git
```

A private repository asks for a username and password. GitHub does not accept your normal password here, so make a [fine-grained token](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens):

1. On GitHub, open Settings, Developer settings, Personal access tokens, Fine-grained tokens.
2. Choose **Only select repositories** and pick `routemates`.
3. Under Permissions, set **Contents** to read-only. Choose a short expiry.
4. Paste the token where the console asks for the password. Never save it in a project file.

### C. Install the packages

In the same console:

```
mkvirtualenv routemates --python=/usr/bin/python3.12
pip install -r ~/routemates/backend/requirements.txt
```

Do not install `requirements-map.txt` there. OSMnx and Matplotlib are only for your laptop, and they would use up the free disk space.

### D. Create the web app

1. Open the **Web** page and click **Add a new web app**.
2. Choose **Manual configuration**, not Flask. The Flask option creates a new empty app.
3. Choose **Python 3.12**, the same version as the virtual environment.
4. In the **Virtualenv** section, enter `/home/yourusername/.virtualenvs/routemates`.

### E. Connect it to your code

On the Web page, open the **WSGI configuration file**. This is the file the server reads to find your Flask app. Delete everything in it and write:

```python
import sys

project = "/home/yourusername/routemates/backend"
if project not in sys.path:
    sys.path.insert(0, project)

from app import app as application
```

The name `application` must stay exactly like this.

### F. Start it

Save the file, go back to the Web page, and click the green **Reload** button. Then open `https://yourusername.pythonanywhere.com`.

These steps follow the PythonAnywhere guides for [Flask](https://help.pythonanywhere.com/pages/Flask/) and [virtual environments](https://help.pythonanywhere.com/pages/VirtualEnvForWebsites).

## 3. Database: SQLite

- The laptop database is not on GitHub, so the online website starts with an empty one. The app creates the file on the first start.
- Add 10 to 15 made-up students through the website itself. This also tests the Add Student page. Keep a list of them, so that you can add them again if needed.
- Do not use real names, phone numbers or registration numbers. The website has no login, so anyone with the link can see, change and delete the data. A registration number with a home location is sensitive information. Real use would first need login, permissions and privacy controls.
- Check that the data stays after you click **Reload**.
- Before the demonstration, download a copy of `backend/data/routemates.db` from the **Files** page as a backup.

## 4. Web Address & Settings

| Setting | Value |
| --- | --- |
| Website | `https://yourusername.pythonanywhere.com` |
| API | The same address with `/api/...` |
| Custom domain | Not needed. Do not buy one |
| CORS | Not needed, because pages and API share one address |
| Environment variables | None |
| Debug mode | Off online. It only runs inside the `__main__` block |

Turn on **Force HTTPS** on the Web page, so that every visitor gets the secure address.

If you add a secret key later, never write it in the code or push a `.env` file to GitHub.

### The one-month limit

A free website stops after one month unless you extend it. PythonAnywhere [sends an email reminder](https://blog.pythonanywhere.com/129), and you can log in and click a button to extend it. If you miss the date, your files stay and you can switch the website on again. Check this one day before the demonstration.

## 5. Services Not Needed

| Service in the example | Why RouteMates does not use it |
| --- | --- |
| Vercel | Flask already serves the pages |
| Render, Railway, ngrok | PythonAnywhere runs the backend. Your laptop is enough for local testing |
| MongoDB Atlas | SQLite is enough and needs no account |
| Cloudflare R2, Cloudinary | Users do not upload files |
| Resend | The website sends no emails |
| OpenAI | Matching uses your own algorithms. An AI service would hide the DSA work |
| Cloudflare Workers | No background jobs |

## 6. Common Problems

When something fails, open the **error log** on the Web page first. The newest error is at the bottom.

| What you see | Likely cause | What to do |
| --- | --- | --- |
| `ModuleNotFoundError: flask` | Wrong virtualenv path or packages not installed | Check step D4, then repeat step C |
| `ModuleNotFoundError: app` or `core` | Wrong folder in the WSGI file | It must end in `/routemates/backend` |
| `FileNotFoundError` for a CSV | File not on GitHub, or a path that depends on the current folder | Fix the path in `config.py`, or commit the file |
| `no such table` | The table is only created inside the `__main__` block | Move that code to the app start |
| 502 or 504 error | `app.run()` runs outside the `__main__` block, or a request takes too long | Fix `app.py`. Use variant D instead of A |
| Home page works, other files give 404 | Capital letters differ in a file name | Rename the file so that it matches the link |
| Old version still shows | Not reloaded, or the browser kept the old files | Click Reload, then press Ctrl+F5 |
| Data never changes | `USE_MOCK` is still `true` | Set it to `false`, push, and update |
| Map area is grey | Tiles or Leaflet did not load | Press F12 and read the Console tab |

A prompt you can use:

```
RouteMates runs on my laptop but fails on PythonAnywhere (free account,
Python 3.12, manual configuration). Here is my WSGI file, app.py,
config.py and the last 30 lines of the error log. Explain the cause in
simple words and give the smallest fix. Do not change anything in core/,
algorithms/ or matching/. Do not suggest paid services.
```

## 7. Updating the Website

Always change the code on the laptop, test it, and push it. Do not edit files directly on PythonAnywhere, because the two copies will become different.

Then, in the PythonAnywhere Bash console:

```
cd ~/routemates
git pull
```

Click **Reload** on the Web page. If `requirements.txt` changed, first run `workon routemates` and install it again.

Reloading clears the waiting requests and the undo history, because the queue and stack live in memory. Students stay, because they are in SQLite.

## 8. Post-Deployment Testing

A successful Reload only means that the server started. Test the online address yourself and write Pass or Fail in `docs/testing/`.

| # | Test on the online website | Expected result | Actual | Pass/Fail |
| --- | --- | --- | --- | --- |
| 1 | Open every page | No missing page, picture or style |  |  |
| 2 | Press F12 and look at the Console | No red errors |  |  |
| 3 | Add, edit and delete a student | The list changes correctly |  |  |
| 4 | Undo the delete | The student comes back |  |  |
| 5 | Add a student with a used registration number | A clear error message |  |  |
| 6 | Find matches with variant D | Ranked passengers with pickup distance, detour and route |  |  |
| 7 | Run the same request with variants A and D | The same matches in the same order |  |  |
| 8 | Compare one result with the laptop, using the same students and limits | The same answer |  |  |
| 9 | Set the detour limit very low | The No Match message, not a crash |  |  |
| 10 | Add two requests to the queue and process them | The first one added is processed first |  |  |
| 11 | Open the Road Map page | Map, main roads, UET marker and OpenStreetMap credit show |  |  |
| 12 | Open the Benchmark page | The saved laptop results show |  |  |
| 13 | Click Reload, then open Students | All students are still there |  |  |
| 14 | Open the website on a phone with mobile data | Readable and usable |  |  |
| 15 | Open it in another browser without your PythonAnywhere login | Everything works |  |  |
| 16 | Open an address that does not exist, and `/data/routemates.db` | A plain 404 page for both |  |  |

- Variant A is slow with many students. Test it online with 10 to 15 students only.
- Do not run the benchmark on the server. Its shared speed would make your timings unreliable.
- If a test fails, fix it on the laptop, push, update, and repeat that test.

A suggested small task for Fareena: do test 14 on their phone, and take the online screenshots.

## 9. Final Report & Demonstration

The SaaS example ends when the product is online. A DSA course project is judged on the data structures and algorithms, so this section matters more than the hosting.

### Final report

| Section | Where the content comes from |
| --- | --- |
| Problem, goal and research | Proposal and Phase 1 |
| System design, diagrams and flowcharts | `docs/diagrams/` |
| Each data structure: why it was chosen and how it works | Phase 6 code and your own notes |
| Each algorithm, with pseudocode | Phase 6 |
| Variants A to D and how they differ | Phase 6 |
| Test cases and results | `docs/testing/` from Phases 7 and 8 |
| Time and space complexity | Phase 7 table |
| Benchmark charts and what they show | Phase 7 |
| Screenshots of the running website | `docs/screenshots/` |
| Limits and future work | No login, shared data, queue lost on restart, no travel times, no seat booking, map choices from Phase 5, Phase 1 ideas |
| Who did what | Both students, honestly |
| Tools and AI help used | Say what AI helped with |

The approved proposal says Tkinter. Write one short paragraph on why it became a website, and that the hand-written DSA core did not change.

### Demonstration plan, about 8 minutes

1. **Problem (1 minute):** what route-aware matching means, with one example.
2. **Website (2 minutes):** add a student, find matches, open the match details and the map.
3. **Data structures (2 minutes):** open the code for the heap and the hash table. Show an undo for the stack and a waiting request for the queue.
4. **Algorithms (2 minutes):** explain Dijkstra and reverse Dijkstra on the first small test map from Phase 6.
5. **Benchmark (1 minute):** compare A with D and explain why D visits fewer junctions.

If your teacher gives a different time, change the minutes but keep the DSA parts.

### Questions to prepare

Both students should be able to answer these without notes:

- Why a min-heap in Dijkstra, and what is the complexity without it?
- How does your hash table handle two keys in the same bucket?
- Why run Dijkstra backwards from UET?
- Why do variants A and D give the same answer?
- Why does BFS not find the shortest road distance?
- What happens in the circular queue when it is full?
- Which parts did each of you write?

### Backup plan

- Keep the project ready to run on the laptop with `.venv\Scripts\python backend/app.py`, with the same students.
- Map pictures need internet, even on the laptop. Keep screenshots or a short screen recording.
- Open the online website 10 minutes before you present.

## 10. Final Deliverables

The first eight come from the course guidelines.

- [ ] Approved project proposal.
- [ ] Complete Python source code.
- [ ] Final project report.
- [ ] System design diagrams and flowcharts.
- [ ] Screenshots of the running application.
- [ ] Test cases and results.
- [ ] Time and space complexity analysis.
- [ ] Final demonstration, practised once by both students.
- [ ] Online website address.
- [ ] GitHub repository link. Give your teacher access if it is private.
- [ ] README with the online address, laptop setup steps and deployment steps.

## 11. Completion Criteria

Phase 8 is complete when:

- The website opens at its public address on a laptop and a phone.
- It uses the real backend, not sample data.
- All tests in section 8 pass, or the failed ones are listed in the report.
- Students stay saved after a Reload.
- Variants A and D give the same matches online.
- No password, token or real student data is on GitHub or the website.
- Everything ran on free plans.
- All course deliverables are ready, and both students can explain the code.

## Important Instructions

- Do not start deployment with failing tests.
- Do not pay for hosting, a domain or an upgrade.
- Do not put tokens or passwords in code, screenshots or the report.
- Do not add new features in this phase. Fix only what is broken.
- Do not let AI write the data structures or algorithms, even to fix a last-minute bug.
- Keep the last hours for the report and practice. If time is short, the working laptop version and the report come before the online website, because the course list does not ask for hosting.

The goal of this phase is a working public website, and a complete project that both of you can explain.
