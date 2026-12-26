"""Grid index for variant D: which passengers live in the map cells near a driver."""


class GridIndex:
    """Uses your HashTable, with (row, column) of a 1 km cell as the key."""

    def __init__(self):
        """Start with an empty grid."""
        raise NotImplementedError("Phase 6")

    def add(self, student, lat, lon):
        """Put a student in the cell of their junction. Many students can share a cell."""
        raise NotImplementedError("Phase 6")

    def remove(self, student, lat, lon):
        """Take a student out of their cell, for example after a move or a delete."""
        raise NotImplementedError("Phase 6")

    def near(self, lat, lon, metres):
        """Return a list of the students in every cell that touches the circle.

        Too many is fine, because the search checks them. Too few is a bug. Do not walk over cells
        outside the rows and columns that hold students, or a huge radius would never finish.
        """
        raise NotImplementedError("Phase 6")
