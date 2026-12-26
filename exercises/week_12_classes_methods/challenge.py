from typing import Union


class Point:
    """A point or vector in two-dimensional space."""

    def __init__(self, x: float = 0, y: float = 0) -> None:
        self.x: float = x
        self.y: float = y

    def __str__(self) -> str:
        return f"({self.x}, {self.y})"

    def distance_to(self, other: "Point") -> float:
        return ((self.x - other.x) ** 2 + (self.y - other.y) ** 2) ** 0.5

    def __add__(self, other: Union["Point", tuple[float, float]]) -> "Point":
        if isinstance(other, Point):
            return Point(self.x + other.x, self.y + other.y)
        if isinstance(other, tuple) and len(other) == 2:
            return Point(self.x + other[0], self.y + other[1])
        return NotImplemented

    def __mul__(self, other: Union["Point", int, float]) -> Union["Point", float]:
        if isinstance(other, Point):
            return self.x * other.x + self.y * other.y
        if isinstance(other, (int, float)):
            return Point(self.x * other, self.y * other)
        return NotImplemented

    def __radd__(self, other: Union["Point", tuple[float, float]]) -> "Point":
        return self.__add__(other)

    def __rmul__(self, other: Union["Point", int, float]) -> Union["Point", float]:
        return self.__mul__(other)
    

    