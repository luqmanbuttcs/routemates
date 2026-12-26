"""The scripts that prepare a computer. create_local_database needs a MySQL root login that is only for tests:

set ROUTEMATES_TEST_ROOT_PASSWORD (it may be empty) for the server of MYSQLHOST and MYSQLPORT. Without it, that test
is skipped, because no test may ask for or guess the root password of a real server.
"""
import os

import mysql.connector
import pytest

from backend import config
from backend.scripts import create_admin, create_local_database, seed_demo


@pytest.fixture
def root(monkeypatch, tmp_path):
    password = os.getenv("ROUTEMATES_TEST_ROOT_PASSWORD")
    if password is None:
        pytest.skip("ROUTEMATES_TEST_ROOT_PASSWORD is not set")
    for name, value in {"HOST": config.MYSQL_HOST, "PORT": config.MYSQL_PORT, "USER": "routemates_script",
                        "DATABASES": ["routemates_script_test"], "PROJECT_FOLDER": tmp_path}.items():
        monkeypatch.setattr(create_local_database, name, value)
    monkeypatch.setattr("getpass.getpass", lambda prompt: password)
    connection = mysql.connector.connect(host=config.MYSQL_HOST, port=config.MYSQL_PORT, user="root", password=password)
    cursor = connection.cursor()
    yield tmp_path / ".env", cursor
    cursor.execute("DROP DATABASE IF EXISTS routemates_script_test")
    cursor.execute("DROP USER IF EXISTS 'routemates_script'@'localhost'")
    connection.close()


def test_local_database_script_makes_a_user_with_few_rights(root):
    env_file, cursor = root
    create_local_database.main()
    values = dict(line.split("=", 1) for line in env_file.read_text(encoding="utf-8").splitlines() if line)
    assert set(values) == {"APP_HOST", "PORT", "STORAGE_SECRET", "MYSQLHOST", "MYSQLPORT", "MYSQLUSER", "MYSQLPASSWORD", "MYSQLDATABASE"}
    assert len(values["STORAGE_SECRET"]) >= 32 and len(values["MYSQLPASSWORD"]) >= 20
    cursor.execute("SHOW GRANTS FOR 'routemates_script'@'localhost'")
    grants = [row[0] for row in cursor.fetchall()]
    assert len(grants) == 2 and grants[0].startswith("GRANT USAGE ON *.*") and "routemates_script_test" in grants[1]
    new = mysql.connector.connect(host="localhost", port=config.MYSQL_PORT, user="routemates_script",
                                  password=values["MYSQLPASSWORD"], database="routemates_script_test")
    new.close()
    old = env_file.read_bytes()
    with pytest.raises(SystemExit, match="already exists"):
        create_local_database.main()
    assert env_file.read_bytes() == old


def test_local_database_script_with_a_wrong_root_password(root, monkeypatch):
    env_file, _ = root
    monkeypatch.setattr("getpass.getpass", lambda prompt: "wrong password")
    with pytest.raises(SystemExit, match="Could not sign in to MySQL as root"):
        create_local_database.main()
    assert not env_file.exists()


@pytest.mark.parametrize("email, name, password, text", [
    ("no-at-sign", "Admin", "Good-word-2026", "not a complete email"),
    ("2099cs001@student.uet.edu.pk", "Admin", "Good-word-2026", "no Student or Driver account needs"),
    ("boss@example.com", " ", "Good-word-2026", "Enter the name"), ("boss@example.com", "Admin", "short1", "8 to 128")])
def test_admin_script_refuses_wrong_answers(empty_database, monkeypatch, capsys, email, name, password, text):
    answers = iter([email, name])
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))
    monkeypatch.setattr("getpass.getpass", lambda prompt: password)
    monkeypatch.setattr("sys.argv", ["create_admin"])
    with pytest.raises(SystemExit, match=text):
        create_admin.main()
    assert password not in capsys.readouterr().out


def test_admin_script_from_the_command_line(empty_database, monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["create_admin", "--reset-password"])
    with pytest.raises(SystemExit, match="no Admin account yet"):
        create_admin.main()
    answers = iter(["Boss@Example.com", "Admin"])
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))
    monkeypatch.setattr("getpass.getpass", lambda prompt: "Good-word-2026")
    monkeypatch.setattr("sys.argv", ["create_admin"])
    create_admin.main()
    assert "ready" in capsys.readouterr().out
    with pytest.raises(SystemExit, match="already an Admin"):
        create_admin.main()


def test_demo_script_needs_an_admin(empty_database, small_map, monkeypatch):
    monkeypatch.setattr("getpass.getpass", lambda prompt: "Good-word-2026")
    with pytest.raises(SystemExit, match="Create the Admin first"):
        seed_demo.main()
