"""Start the application once, and remember what went wrong if something did."""
import logging

from backend.services import map_service
from backend.storage import database, map_files


class AppState:
    """Problems found while starting. The pages show them instead of crashing."""

    def __init__(self):
        self.map_problem = None
        self.database_problem = None

    def start(self):
        try:
            map_service.load()
        except map_files.MapFileError as error:
            self.map_problem = str(error)
            logging.getLogger("routemates").error("The road map could not be loaded: %s", error)
        self.connect_database()

    def connect_database(self):
        """Bring the tables up to date. The pages can call this again after MySQL was started."""
        try:
            database.migrate()
            self.database_problem = None
        except database.StorageError as error:
            self.database_problem = str(error)


state = AppState()
