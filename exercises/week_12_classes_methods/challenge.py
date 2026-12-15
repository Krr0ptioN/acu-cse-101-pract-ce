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

    # Challenge 1 (String Methods): Readable Points
    # Return the point as "(x, y)". For example, Point(3, 4) becomes "(3, 4)".
    def __str__(self):
        # TODO: Return a readable representation of this point.
        pass

    def __str__(self):
        return f"({self.x}, {self.y})"

    # Challenge 2 (Instance Methods): Distance
    # Return the Euclidean distance from this point to other.
    def distance_to(self, other): # type: ignore
        # TODO: Calculate and return the distance between the two points.
        pass

    def distance_to(self, other):
        return math.hypot(self.x - other.x, self.y - other.y)

    # Challenge 3 (Operator Overloading): Addition
    # Return a new Point that is the coordinate-wise sum.
    # Support another Point or a two-item tuple, such as point + (2, 3).
    def __add__(self, other): # type: ignore
        # TODO: Add coordinates without modifying either operand.
        pass
    def __add__(self, other):
        if isinstance(other, Point):
            return Point(self.x + other.x, self.y + other.y)
        if isinstance(other, tuple) and len(other) == 2:
            return Point(self.x + other[0], self.y + other[1])
        return NotImplemented

    # Challenge 4 (Operator Overloading): Multiplication
    # For a number, return a scaled Point. For another Point, return the dot
    # product (a number). Unsupported operands should return NotImplemented.
    def __mul__(self, other): # type: ignore
        # TODO: Implement scalar multiplication and the dot product.
        pass

    def __mul__(self, other):
        if isinstance(other, Point):
            return self.x * other.x + self.y * other.y
        if isinstance(other, (int, float)) and not isinstance(other, bool):
            return Point(self.x * other, self.y * other)
        return NotImplemented

    # Support expressions where the number or tuple appears on the left.
    def __radd__(self, other): # type: ignore
        # TODO: Reuse the addition behavior.
        pass

    def __radd__(self, other):
        return self.__add__(other)
    def __rmul__(self, other): # type: ignore
        # TODO: Reuse the multiplication behavior.
        pass

    def __rmul__(self, other):
        return self.__mul__(other)