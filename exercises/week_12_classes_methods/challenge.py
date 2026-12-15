"""Week 12 Graded Challenges: Object-Oriented Methods and Operator Overloading.

Complete the methods below. Return results; do not use input(). Keep the class,
method names, and parameters unchanged so the automated tests can call them.
"""


import math

class Point:
    """A point or vector in two-dimensional space."""

    def __init__(self, x=0, y=0):
        self.x = x
        self.y = y

    # Challenge 1: String Methods
    def __str__(self):
        return f"({self.x}, {self.y})"

    # Challenge 2: Distance
    def distance_to(self, other):
        return math.sqrt((self.x - other.x)**2 + (self.y - other.y)**2)

    # Challenge 3: Addition
    def __add__(self, other):
        if isinstance(other, Point):
            return Point(self.x + other.x, self.y + other.y)

        elif isinstance(other, tuple) and len(other) == 2:
            return Point(self.x + other[0], self.y + other[1])

        return NotImplemented

    # Challenge 4: Multiplication
    def __mul__(self, other):
        if isinstance(other, (int, float)):
            return Point(self.x * other, self.y * other)

        elif isinstance(other, Point):
            return self.x * other.x + self.y * other.y

        return NotImplemented

    # Reverse Addition
    def __radd__(self, other):
        return self.__add__(other)

    # Reverse Multiplication
    def __rmul__(self, other):
        return self.__mul__(other)