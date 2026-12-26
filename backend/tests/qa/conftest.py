"""The systematic tests of docs/testing. They share the small map, the test database and World."""
from backend.tests.app.conftest import empty_database, map_folder, small_map, world  # noqa: F401  (fixtures)
