"""Week 12 Guided Workshop: Object-Oriented Methods and Operator Overloading.

Think Python: Chapter 17. Complete the prompts with your instructor or TA.
"""


import math


class Point:
    """Two-dimensional point helper methods for practice exercises."""

    def __init__(self, x: float = 0, y: float = 0):
        self.x: float = x
        self.y: float = y

    def __str__(self) -> str:
        return f"({self.x}, {self.y})"

    def __repr__(self) -> str:
        return f"Point({self.x}, {self.y})"

    def __eq__(self, other: object) -> bool:
        if isinstance(other, Point):
            return self.x == other.x and self.y == other.y
        return NotImplemented

    def move(self, dx: float, dy: float) -> None:
        self.x += dx
        self.y += dy

    def distance_from_origin(self) -> float:
        return math.hypot(self.x, self.y)

    def distance_to(self, other: "Point") -> float:
        return math.hypot(self.x - other.x, self.y - other.y)

    def __add__(self, other: object):
        if isinstance(other, Point):
            return Point(self.x + other.x, self.y + other.y)
        if isinstance(other, tuple) and len(other) == 2:
            a, b = other
            if isinstance(a, (int, float)) and isinstance(b, (int, float)):
                if not isinstance(a, bool) and not isinstance(b, bool):
                    return Point(self.x + a, self.y + b)
        return NotImplemented

    def __radd__(self, other: object):
        return self.__add__(other)

    def __sub__(self, other: object):
        if isinstance(other, Point):
            return Point(self.x - other.x, self.y - other.y)
        return NotImplemented

    def __mul__(self, other: object):
        if isinstance(other, Point):
            return self.x * other.x + self.y * other.y
        if isinstance(other, bool):
            return NotImplemented
        if isinstance(other, (int, float)):
            return Point(self.x * other, self.y * other)
        return NotImplemented

    def __rmul__(self, other: object):
        return self.__mul__(other)


if __name__ == "__main__":
    p1 = Point(3, 4)
    p2 = Point(1, 2)
    print("p1:", p1)
    print("Uzaklık:", p1.distance_to(p2))
    print("Toplam:", p1 + p2)
    print("Skaler çarpım:", 2 * p1)