"""The two small maps of Phase 6, with answers calculated by hand."""


def two_way(start, end, metres):
    return [(start, end, metres), (end, start, metres)]


class SmallMap:
    def __init__(self, positions, roads, uet, riders):
        self.positions = positions   # [latitude, longitude] of each junction
        self.roads = roads           # (start, end, metres), one direction each
        self.uet = uet
        self.riders = riders         # (registration, vertex)


FIRST = SmallMap(
    positions=[[31.47198, 74.35610], [31.48277, 74.36560], [31.49446, 74.34871], [31.46389, 74.34766],
               [31.57990, 74.35610], [31.47468, 74.38776], [31.46838, 74.36349]],
    roads=(two_way(0, 4, 14000) + two_way(0, 1, 2000) + two_way(1, 4, 12800) + two_way(0, 2, 3100)
           + two_way(2, 4, 12100) + two_way(0, 3, 1500) + two_way(3, 4, 14400) + two_way(0, 5, 3500)
           + two_way(5, 4, 13400) + [(0, 6, 1000)]),
    uet=4,
    riders=[("Sara", 1), ("Hamza", 2), ("Ayesha", 3), ("Bilal", 5), ("Junction6", 6)],
)

SECOND = SmallMap(
    positions=[[31.50795, 74.35610], [31.51335, 74.36243], [31.52144, 74.34660], [31.50345, 74.36032],
               [31.57990, 74.35610], [31.50975, 74.38248], [31.51155, 74.38354]],
    roads=(two_way(0, 4, 10000) + [(0, 1, 1000)] + two_way(1, 4, 9500) + two_way(0, 2, 2000)
           + two_way(2, 4, 8500) + [(3, 0, 800)] + two_way(3, 4, 9700) + two_way(5, 6, 300)),
    uet=4,
    riders=[("2025-CS-912", 1), ("2025-CS-911", 2), ("2025-CS-910", 2), ("2025-CS-913", 3), ("2025-CS-914", 5)],
)
