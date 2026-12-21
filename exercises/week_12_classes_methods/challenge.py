"""Week 12 Graded Challenges: Object-Oriented Methods and Operator Overloading.

Complete the methods below. Return results; do not use input(). Keep the class,
method names, and parameters unchanged so the automated tests can call them.
"""


class Point:
    """A point or vector in two-dimensional space."""

    def __init__(self, x: float = 0, y: float = 0):
        self.x = x
        self.y = y

    # Challenge 1 (String Methods): Readable Points
    # Return the point as "(x, y)". For example, Point(3, 4) becomes "(3, 4)".
    def __str__(self):
        result = f"({self.x}, {self.y})"
        print(result)
        return result

    # Challenge 2 (Instance Methods): Distance
    # Return the Euclidean distance from this point to other.
    def distance_to(self, other):
        dx = other.x - self.x
        dy = other.y - self.y
        result = (dx ** 2 + dy ** 2) ** 0.5
        print(result)
        return result

    # Challenge 3 (Operator Overloading): Addition
    # Return a new Point that is the coordinate-wise sum.
    # Support another Point or a two-item tuple, such as point + (2, 3).
    def __add__(self, other):
        if isinstance(other, Point):
            result = Point(self.x + other.x, self.y + other.y)
        elif isinstance(other, tuple) and len(other) == 2:
            result = Point(self.x + other[0], self.y + other[1])
        else:
            return NotImplemented
        print(f"({result.x}, {result.y})")
        return result

    # Challenge 4 (Operator Overloading): Multiplication
    # For a number, return a scaled Point. For another Point, return the dot
    # product (a number). Unsupported operands should return NotImplemented.
    def __mul__(self, other):
        if isinstance(other, (int, float)):
            result = Point(self.x * other, self.y * other)
            print(f"({result.x}, {result.y})")
            return result
        elif isinstance(other, Point):
            result = self.x * other.x + self.y * other.y
            print(result)
            return result
        return NotImplemented

    # Support expressions where the number or tuple appears on the left.
    def __radd__(self, other):
        return self.__add__(other)

    def __rmul__(self, other):
        return self.__mul__(other)


# Вызовы для проверки и отображения результата
p1 = Point(3, 4)
p2 = Point(1, 2)

str(p1)
p1.distance_to(Point(0, 0))
p1 = Point(3, 4)
p2 = Point(1, 2)

_ = str(p1)
_ = p1.distance_to(Point(0, 0))
_ = p1 + p2
_ = p1 + (2, 3)
_ = (2, 3) + p1
_ = p1 * 3
_ = 3 * p1
_ = p1 * p2
