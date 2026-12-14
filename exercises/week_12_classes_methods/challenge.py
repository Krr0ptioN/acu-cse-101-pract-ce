"""Week 12 Graded Challenges: Object-Oriented Methods and Operator Overloading.

Complete the methods below. Return results; do not use input(). Keep the class,
method names, and parameters unchanged so the automated tests can call them.
"""

import math
from numbers import Real


class Point:
    def __init__(self, x, y):
        self.x = x
        self.y = y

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

    def __radd__(self, other):
        # (3, 4) + Point(1, 2) burada çalışır
        return self.__add__(other)

    def __mul__(self, other):
        if isinstance(other, Real):
            return Point(self.x * other, self.y * other)
        if isinstance(other, Point):
            return self.x * other.x + self.y * other.y
        return NotImplemented

    def __rmul__(self, other):
        # 2 * Point(2, -3) burada çalışır
        if isinstance(other, Real):
            return Point(self.x * other, self.y * other)
        return NotImplemented
