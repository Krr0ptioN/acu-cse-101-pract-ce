"""Automated unit tests for Week 12 guided practice."""

from .practice import Point


def test_distance_from_origin():
    assert Point(3, 4).distance_from_origin() == 5
    assert Point(0, 0).distance_from_origin() == 0


def test_move_updates_the_same_point_and_returns_none():
    point = Point(3, 4)

    result = point.move(-1, 2)

    assert result is None
    assert (point.x, point.y) == (2, 6)


def test_string_representation():
    assert str(Point(3, 4)) == "(3, 4)"


def test_addition_returns_a_new_point_without_changing_inputs():
    first = Point(1, 2)
    second = Point(3, 4)

    result = first + second

    assert isinstance(result, Point)
    assert result is not first and result is not second
    assert (result.x, result.y) == (4, 6)
    assert (first.x, first.y) == (1, 2)
    assert (second.x, second.y) == (3, 4)
