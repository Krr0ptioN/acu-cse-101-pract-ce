"""Week 12 Guided Workshop: Object-Oriented Methods and Operator Overloading.

Think Python: Chapter 17. Complete the prompts with your instructor or TA.
"""

import math


class Point:
    """A point in two-dimensional space."""

    def __init__(self, x=0, y=0):
        self.x = x
        self.y = y

    # 1. Instance Methods: Distance from the Origin
    def distance_from_origin(self):
        return math.sqrt(self.x * self.x + self.y * self.y)

    # 2. Modifiers: Move a Point
    def move(self, dx, dy):
        self.x += dx
        self.y += dy

    # 3. String Methods: Display a Point
    def __str__(self):
        return f"({self.x}, {self.y})"

    # 4. Operator Overloading: Add Points
    def __add__(self, other):
        if isinstance(other, Point):
            return Point(self.x + other.x, self.y + other.y)
        return NotImplemented


if __name__ == "__main__":
    start = Point(3, 4)
    print("Distance from origin:", start.distance_from_origin())
    print("Moved point:", start + Point(1, -2))
