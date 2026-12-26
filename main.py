"""Start RouteMates: .venv\\Scripts\\python main.py, then open http://127.0.0.1:8080"""
import logging

from nicegui import app, ui

from backend import config
from backend.services.app_state import state
from ui.pages import account, admin, driver, lab, public, student  # noqa: F401  (each file adds its pages)


@app.get("/health", include_in_schema=False)
def health():
    """Says that the web server works. It does not wake up the database."""
    return {"status": "ok"}


def start():
    """Load the map and prepare MySQL once, then serve the pages."""
    if len(config.STORAGE_SECRET) < 32:
        raise SystemExit("STORAGE_SECRET is missing or shorter than 32 characters. "
                         "See .env.example, or run backend.scripts.create_local_database.")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    # NiceGUI asks each new page whether the menu is open. A visitor who leaves within a second never answers, which is no error.
    logging.getLogger("nicegui").addFilter(lambda record: "JavaScript did not respond" not in record.getMessage())
    state.start()
    for problem in (state.database_problem, state.map_problem):
        if problem:
            print("Attention:", problem)
    # reload=False: the application starts once and never restarts by itself
    ui.run(host=config.APP_HOST, port=config.APP_PORT, title="RouteMates", favicon="🚗", language="en-US", reload=False, show=False,
           storage_secret=config.STORAGE_SECRET,
           session_middleware_kwargs={"https_only": config.COOKIE_SECURE, "same_site": "lax", "max_age": 8 * 3600})


if __name__ in {"__main__", "__mp_main__"}:
    start()
