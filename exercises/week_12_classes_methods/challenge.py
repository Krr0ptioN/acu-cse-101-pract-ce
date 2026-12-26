class Point:
    def __init__(self, x: int | float, y: int | float):
        self.x = x
        self.y = y

    # Challenge 1 (String Methods): Readable Points
    def __str__(self):
        return f"({self.x}, {self.y})"

    # Challenge 2 (Instance Methods): Distance
    def distance_to(self, other):
        return ((other.x - self.x) ** 2 + (other.y - self.y) ** 2) ** 0.5

    # Challenge 3 (Operator Overloading): Addition
    def __add__(self, other):
        if isinstance(other, Point):
            return Point(self.x + other.x, self.y + other.y)
        if isinstance(other, tuple) and len(other) == 2:
            return Point(self.x + other[0], self.y + other[1])
        return NotImplemented

    # Challenge 4 (Operator Overloading): Multiplication
    def __mul__(self, other):
        if isinstance(other, Point):
            return self.x * other.x + self.y * other.y
        if isinstance(other, (int, float)) and not isinstance(other, bool):
            return Point(self.x * other, self.y * other)
        return NotImplemented

    def __radd__(self, other):
        return self.__add__(other)

    def __rmul__(self, other):
        return self.__mul__(other)
