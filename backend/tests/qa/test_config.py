"""V-001 to V-003, Y-005: wrong settings stop the start with one clear line, and never with a traceback."""
import os
import subprocess
import sys

import pytest

from backend.config import PROJECT_FOLDER


def start(program, **settings):
    """Run a small program in a new Python with these environment variables."""
    return subprocess.run([sys.executable, *program], cwd=PROJECT_FOLDER, env={**os.environ, **settings},
                          capture_output=True, text=True, timeout=60)


@pytest.mark.parametrize("name, value", [
    ("PORT", "web"), ("PORT", "0"), ("PORT", "70000"), ("PORT", "-1"), ("MYSQLPORT", "33.06"), ("MAX_CAR_PASSENGERS", "15"),
    ("MAX_CAR_PASSENGERS", "many"), ("COOKIE_SECURE", "true"), ("STUDENT_EMAIL_PATTERN", "([")])
def test_wrong_setting(name, value):
    answer = start(["-c", "import backend.config"], **{name: value})
    assert answer.returncode == 1 and name in answer.stderr and "Traceback" not in answer.stderr
    assert len(answer.stderr.strip().splitlines()) == 1


@pytest.mark.parametrize("secret", ["", "too-short"])
def test_short_storage_secret(secret):
    answer = start(["main.py"], STORAGE_SECRET=secret)
    assert answer.returncode == 1 and "STORAGE_SECRET" in answer.stderr and "Traceback" not in answer.stderr
    assert not secret or secret not in answer.stderr


def test_defaults_are_used_for_empty_settings():
    show = "from backend import config as c; print(c.APP_PORT, c.COOKIE_SECURE, c.MAX_CAR_PASSENGERS)"
    assert start(["-c", show], PORT="", COOKIE_SECURE="", MAX_CAR_PASSENGERS="").stdout.split() == ["8080", "False", "7"]
    assert start(["-c", show], PORT="9000", COOKIE_SECURE="yes").stdout.split() == ["9000", "True", "7"]


def test_production_defaults_are_safe():
    show = "from backend import config as c; print(c.APP_HOST, repr(c.STORAGE_SECRET), repr(c.CLIENT_IP_HEADER))"
    clean = {name: "" for name in ("STORAGE_SECRET", "CLIENT_IP_HEADER")}
    environment = {key: value for key, value in os.environ.items() if key != "APP_HOST"}
    answer = subprocess.run([sys.executable, "-c", show], cwd=PROJECT_FOLDER, env={**environment, **clean},
                            capture_output=True, text=True, timeout=60).stdout
    assert answer.split() == ["127.0.0.1", "''", "''"]
