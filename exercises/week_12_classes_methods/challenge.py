"""Week 12 Graded Challenges: Object-Oriented Methods and Operator Overloading.

Complete the methods below. Return results; do not use input(). Keep the class,
method names, and parameters unchanged so the automated tests can call them.
"""


import math


class Point:
    """A point or vector in two-dimensional space."""

    def __init__(self, x: float = 0, y: float = 0):
        self.x: float = x
        self.y: float = y

    def __str__(self):
        return f"({self.x}, {self.y})"

    def distance_to(self, other):
        return math.hypot(self.x - other.x, self.y - other.y)

    def __add__(self, other):
        if isinstance(other, Point):
            return Point(self.x + other.x, self.y + other.y)
        if isinstance(other, tuple) and len(other) == 2:
            return Point(self.x + other[0], self.y + other[1])
        return NotImplemented

    def __mul__(self, other):
        if isinstance(other, Point):
            return self.x * other.x + self.y * other.y
        if isinstance(other, bool):
            return NotImplemented
        if isinstance(other, int) or isinstance(other, float):
            return Point(self.x * other, self.y * other)
        return NotImplemented

    def __radd__(self, other):
        return self.__add__(other)

    def __rmul__(self, other):
        return self.__mul__(other)