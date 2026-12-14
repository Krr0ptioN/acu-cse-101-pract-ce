"""Automated unit tests for Week 12 graded challenges."""

import math
from numbers import Real

import pytest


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


@pytest.mark.parametrize(
    "point, expected",
    [(Point(3, 4), "(3, 4)"), (Point(-1.5, 0), "(-1.5, 0)")],
)
def test_point_string(point, expected):
    assert str(point) == expected


@pytest.mark.parametrize(
    "first, second, expected",
    [
        (Point(0, 0), Point(3, 4), 5),
        (Point(-2, 1), Point(4, 9), 10),
        (Point(2, 3), Point(2, 3), 0),
    ],
)
def test_distance_to(first, second, expected):
    assert first.distance_to(second) == pytest.approx(expected)


@pytest.mark.parametrize(
    "left, right, expected",
    [
        (Point(1, 2), Point(3, 4), (4, 6)),
        (Point(1, 2), (3, 4), (4, 6)),
        ((3, 4), Point(1, 2), (4, 6)),
    ],
)
def test_addition_returns_a_new_point(left, right, expected):
    left_before = (left.x, left.y) if isinstance(left, Point) else None
    right_before = (right.x, right.y) if isinstance(right, Point) else None
    result = left + right

    assert isinstance(result, Point)
    assert (result.x, result.y) == expected
    if isinstance(left, Point):
        assert (left.x, left.y) == left_before
    if isinstance(right, Point):
        assert (right.x, right.y) == right_before


def test_multiplication_supports_scalars_and_dot_products():
    point = Point(2, -3)

    scaled = point * 2
    reverse_scaled = 2 * point
    assert isinstance(scaled, Point)
    assert (scaled.x, scaled.y) == (4, -6)
    assert isinstance(reverse_scaled, Point)
    assert (reverse_scaled.x, reverse_scaled.y) == (4, -6)
    assert point * Point(4, 5) == -7
    assert (point.x, point.y) == (2, -3)


def test_unsupported_operands_return_not_implemented():
    point = Point(1, 2)

    assert Point.__add__(point, "invalid") is NotImplemented
    assert Point.__mul__(point, "invalid") is NotImplemented