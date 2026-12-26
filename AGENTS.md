# Rules for AI tools in RouteMates

## The most important rule
`backend/core/`, `backend/algorithms/` and `backend/matching/` are the graded part. Until 26 Dec 2026 only the students
were to write them. On that day Luqman changed this rule: AI may write and change this code.
- Never say or suggest that the students wrote code that AI wrote.
- Explain every change so that both students can defend it, and keep `docs/dsa-study-guide.md` correct.
- The professor's textbook (CLRS, 4th edition) comes first, then the Coder Army lessons. Name any part that neither covers.
- In these folders: no dict, set, heapq, deque, bisect, sorted(), .sort(), hash() and no graph library.

## Architecture (decided 26 Dec 2026)
- Python 3.14.11, NiceGUI, MySQL, MySQL Connector/Python, Argon2id. No Flask, Tkinter, SQLite, or HTML/CSS/JS files.
- One application. Local and online differ only in environment variables (`backend/config.py`).
- Three roles: STUDENT, DRIVER, ADMIN (exactly one Admin). `ui/` calls `backend/services/`, never MySQL or the matching itself.
- Every service that changes something calls `accounts.require` first and locks in this order: offer, request, booking.
- Change the tables only with a new numbered file in `backend/storage/migrations/`.
- No email service, verification codes, payments, chat, live positions or ratings.
- Always use `%s` parameters in SQL. Keep connections short.
- networkx only in `backend/tests/`. OSMnx only in `backend/scripts/export_map.py`.

## Git
- Work on a feature branch. Do not push, merge, force-push or deploy without the owner's clear permission.
- Never commit `.env`, passwords, real student data or the students' own registration numbers.

## Commands (from the main folder)
- Run: `.venv\Scripts\python main.py`
- Tests: `.venv\Scripts\python -m pytest`
- Never invent a test result, a benchmark number or a map position.
