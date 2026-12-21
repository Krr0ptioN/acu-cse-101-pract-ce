"""Week 12 Graded Challenges: Object-Oriented Methods and Operator Overloading.

Complete the methods below. Return results; do not use input(). Keep the class,
method names, and parameters unchanged so the automated tests can call them.
"""


class Point:
    """A point or vector in two-dimensional space."""

    def __init__(self, x: float = 0, y: float = 0):
        self.x = x
        self.y = y

    # Challenge 1: Readable Points
    def __str__(self):
        return f"({self.x}, {self.y})"

    # Challenge 2: Distance
    def distance_to(self, other):
        return ((self.x - other.x) ** 2 +
                (self.y - other.y) ** 2) ** 0.5

    # Challenge 3: Addition
    def __add__(self, other):
        if isinstance(other, Point):
            return Point(self.x + other.x, self.y + other.y)

        if isinstance(other, tuple) and len(other) == 2:
            return Point(self.x + other[0], self.y + other[1])

        return NotImplemented

    # Challenge 4: Multiplication
    def __mul__(self, other):
        if isinstance(other, Point):
            return self.x * other.x + self.y * other.y

        if isinstance(other, (int, float)):
            return Point(self.x * other, self.y * other)

        return NotImplemented

    # Reverse addition
    def __radd__(self, other):
        return self.__add__(other)

    # Reverse multiplication
    def __rmul__(self, other):
        return self.__mul__(other)