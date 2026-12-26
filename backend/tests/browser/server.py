"""Start the real application like `python main.py`, and measure which lines run when ROUTEMATES_COVERAGE_FILE is set.

It ends when its standard input closes, so that the measurement can still be saved. Windows has no gentle way to stop a program.
"""
import os
import runpy
import sys
from threading import Thread


def wait_for_the_end(measured):
    sys.stdin.read()
    if measured:
        measured.stop()
        measured.save()
    os._exit(0)


if __name__ == "__main__":
    measured = None
    if os.environ.get("ROUTEMATES_COVERAGE_FILE"):
        import coverage
        measured = coverage.Coverage(config_file=".coveragerc", context="Chrome or Edge")
        measured.set_option("run:dynamic_context", None)
        measured.start()
    Thread(target=wait_for_the_end, args=(measured,), daemon=True).start()
    runpy.run_path("main.py", run_name="__main__")
