"""Week 12 Guided Workshop: Object-Oriented Methods and Operator Overloading.

Think Python: Chapter 17. Complete the prompts with your instructor or TA.
"""


class Point:
    """A point in two-dimensional space."""

    def __init__(self, x=0, y=0):
        self.x = x
        self.y = y

    # 1. Instance Methods: Distance from the Origin
    def distance_from_origin(self):
        # TODO: Return the distance from this point to (0, 0).
        return float((self.x**2+self.y**2)**1/2)

    # 2. Modifiers: Move a Point
    def move(self, dx, dy):
        # TODO: Shift this point in place and return None.
        pass

    # 3. String Methods: Display a Point
    def __str__(self):
        # TODO: Return this point as "(x, y)".
        pass

    # 4. Operator Overloading: Add Points
    def __add__(self, other):
        # TODO: Return a new Point with summed coordinates.
        pass


if __name__ == "__main__":
    start = Point(3, 4)
    print("Distance from origin:", start.distance_from_origin())
    print("Moved point:", start + Point(1, -2))
