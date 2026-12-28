"""Automated unit tests for Week 11 graded challenges."""

import pytest

from .challenge import Time, add_times, increment_time, seconds_to_time, time_to_seconds


@pytest.mark.parametrize(
    "time, expected",
    [
        (Time(0, 0, 0), 0),
        (Time(1, 30, 0), 5400),
        (Time(23, 59, 59), 86399),
        (Time(10, 2, 3), 36123),
    ],
)
def test_time_to_seconds(time, expected):
    assert time_to_seconds(time) == expected, "Return seconds elapsed since midnight."


@pytest.mark.parametrize(
    "seconds, expected",
    [
        (0, (0, 0, 0)),
        (5400, (1, 30, 0)),
        (90061, (1, 1, 1)),
        (86400, (0, 0, 0)),
        (172805, (0, 0, 5)),
    ],
)
def test_seconds_to_time(seconds, expected):
    result = seconds_to_time(seconds)
    assert isinstance(result, Time), "Return a Time object."
    assert (result.hour, result.minute, result.second) == expected


@pytest.mark.parametrize(
    "first, second, expected",
    [
        (Time(1, 45, 30), Time(2, 20, 40), (4, 6, 10)),
        (Time(23, 59, 50), Time(0, 0, 20), (0, 0, 10)),
        (Time(0, 0, 0), Time(0, 0, 0), (0, 0, 0)),
    ],
)
def test_add_times_is_pure(first, second, expected):
    first_before = (first.hour, first.minute, first.second)
    second_before = (second.hour, second.minute, second.second)

    result = add_times(first, second)

    assert isinstance(result, Time), "Return a Time object."
    assert result is not first and result is not second, "Return a new object."
    assert (result.hour, result.minute, result.second) == expected
    assert (first.hour, first.minute, first.second) == first_before
    assert (second.hour, second.minute, second.second) == second_before


@pytest.mark.parametrize(
    "start, seconds, expected",
    [
        ((1, 59, 50), 20, (2, 0, 10)),
        ((23, 59, 50), 20, (0, 0, 10)),
        ((12, 0, 0), 86400, (12, 0, 0)),
    ],
)
def test_increment_time_modifies_same_object(start, seconds, expected):
    time = Time(*start)

    result = increment_time(time, seconds)

    assert result is None, "A modifier should update the object and return None."
    assert (time.hour, time.minute, time.second) == expected
