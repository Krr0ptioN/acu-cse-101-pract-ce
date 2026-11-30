"""Automated unit tests for Week 11 guided practice."""

import pytest

from .practice import (
    Time,
    add_times,
    increment_time,
    make_time,
    seconds_to_time,
    time_to_seconds,
)


def test_make_time():
    time = make_time(3, 25, 7)
    assert isinstance(time, Time)
    assert (time.hour, time.minute, time.second) == (3, 25, 7)


@pytest.mark.parametrize(
    "time, expected",
    [(Time(0, 0, 0), 0), (Time(1, 30, 0), 5400), (Time(23, 59, 59), 86399)],
)
def test_time_to_seconds(time, expected):
    assert time_to_seconds(time) == expected


@pytest.mark.parametrize(
    "seconds, expected",
    [(0, (0, 0, 0)), (5400, (1, 30, 0)), (90061, (1, 1, 1)), (86400, (0, 0, 0))],
)
def test_seconds_to_time(seconds, expected):
    time = seconds_to_time(seconds)
    assert isinstance(time, Time)
    assert (time.hour, time.minute, time.second) == expected


def test_add_times_returns_new_object_without_modifying_inputs():
    first = Time(1, 45, 30)
    second = Time(2, 20, 40)

    result = add_times(first, second)

    assert isinstance(result, Time)
    assert result is not first and result is not second
    assert (result.hour, result.minute, result.second) == (4, 6, 10)
    assert (first.hour, first.minute, first.second) == (1, 45, 30)
    assert (second.hour, second.minute, second.second) == (2, 20, 40)


def test_increment_time_modifies_in_place_and_returns_none():
    time = Time(1, 59, 50)

    result = increment_time(time, 20)

    assert result is None
    assert (time.hour, time.minute, time.second) == (2, 0, 10)


def test_increment_time_wraps_at_midnight():
    time = Time(23, 59, 50)
    increment_time(time, 20)
    assert (time.hour, time.minute, time.second) == (0, 0, 10)
