"""Grid index for variant D: which passengers live in the map cells near a driver.

Not in the textbook. It is our own use of the hash table: the key is the (row, column) of a cell.
"""
import math

from backend.algorithms.haversine import EARTH_RADIUS_METRES
from backend.core.hash_table import HashTable
from backend.core.linked_list import LinkedList

CELL_METRES = 1000
MAP_LATITUDE = 31.5              # a degree of longitude is shorter in Lahore than at the equator
CELL_LATITUDE = math.degrees(CELL_METRES / EARTH_RADIUS_METRES)
CELL_LONGITUDE = CELL_LATITUDE / math.cos(math.radians(MAP_LATITUDE))


def row_of(lat):
    """The row of the cell with this latitude. O(1)."""
    return math.floor(lat / CELL_LATITUDE)


def column_of(lon):
    """The column of the cell with this longitude. O(1)."""
    return math.floor(lon / CELL_LONGITUDE)


def longitude_reach(lat, metres):
    """How many degrees east or west a circle around this latitude reaches. O(1)."""
    angle = metres / EARTH_RADIUS_METRES
    if abs(math.radians(lat)) + angle >= math.pi / 2:
        return 360                                   # the circle holds a pole, so every longitude
    return math.degrees(math.asin(math.sin(angle) / math.cos(math.radians(lat))))


class GridIndex:
    """HashTable from (row, column) of a 1 km cell to a LinkedList of the students in it."""

    def __init__(self):
        """Start with an empty grid. O(1)."""
        self.cells = HashTable()
        self.first_row = self.last_row = None        # the rows and columns that were ever used
        self.first_column = self.last_column = None

    def add(self, student, lat, lon):
        """Put a student in the cell of their junction. Many students can share a cell. O(1) on average."""
        row = row_of(lat)
        column = column_of(lon)
        students = self.cells.get((row, column))
        if students is None:
            students = LinkedList()
            self.cells.put((row, column), students)
        students.add_first(student)
        if self.first_row is None:
            self.first_row = self.last_row = row
            self.first_column = self.last_column = column
        self.first_row = min(self.first_row, row)
        self.last_row = max(self.last_row, row)
        self.first_column = min(self.first_column, column)
        self.last_column = max(self.last_column, column)

    def remove(self, student, lat, lon):
        """Take a student out of their cell. O(students in the cell). ValueError if they are not in it."""
        cell = (row_of(lat), column_of(lon))
        students = self.cells.get(cell)
        number = student.registration_number
        if students is None or not students.remove(lambda other: other.registration_number == number):
            raise ValueError(f"{number} is not in this cell of the grid")
        if len(students) == 0:
            self.cells.remove(cell)

    def near(self, lat, lon, metres):
        """Return a list of the students in every cell that touches the circle. O(cells + students found).

        Too many is fine, because the search checks them. Too few would be a bug. Cells outside the
        rows and columns that were ever used are not visited, so a huge radius also finishes.
        """
        found = []
        if self.first_row is None:
            return found
        up = math.degrees(metres / EARTH_RADIUS_METRES)
        side = longitude_reach(lat, metres)
        for row in range(max(row_of(lat - up), self.first_row), min(row_of(lat + up), self.last_row) + 1):
            for column in range(max(column_of(lon - side), self.first_column),
                                min(column_of(lon + side), self.last_column) + 1):
                students = self.cells.get((row, column))
                if students is not None:
                    for student in students:
                        found.append(student)
        return found
