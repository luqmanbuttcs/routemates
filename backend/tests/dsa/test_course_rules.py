"""The course does not accept built-ins in place of manual work, so check our own files for them."""

import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent
FILES = [p for folder in ("core", "algorithms", "matching") for p in sorted((ROOT / folder).glob("*.py"))]
BANNED_MODULES = {"heapq", "collections", "queue", "bisect", "networkx", "osmnx"}
BANNED_CALLS = {"dict", "set", "frozenset", "sorted", "hash"}
BANNED_SYNTAX = (ast.Dict, ast.DictComp, ast.Set, ast.SetComp)


def find_built_ins(source):
    found = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found += [a.name for a in node.names if a.name.split(".")[0] in BANNED_MODULES]
        elif isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] in BANNED_MODULES:
            found.append(node.module)
        elif isinstance(node, BANNED_SYNTAX):
            found.append(type(node).__name__)
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in BANNED_CALLS:
                found.append(node.func.id)
            elif isinstance(node.func, ast.Attribute) and node.func.attr == "sort":
                found.append("list.sort")
    return found


@pytest.mark.parametrize("path", FILES, ids=lambda p: f"{p.parent.name}/{p.name}")
def test_no_built_in_shortcuts(path):
    assert find_built_ins(path.read_text(encoding="utf-8")) == []


def test_checker_catches_shortcuts():
    source = "import heapq\nx = {}\ny = sorted([2, 1])\ny.sort()\nz = hash('a')"
    assert sorted(find_built_ins(source)) == ["Dict", "hash", "heapq", "list.sort", "sorted"]
