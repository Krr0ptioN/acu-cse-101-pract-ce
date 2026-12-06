"""Week 11 Graded Challenges: Classes and Functions.

Complete the functions below. Replace pass with your code.
Return results; do not use input(). Keep names and parameters unchanged.
"""


class Time:
    """Represents a time of day with hour, minute, and second attributes."""

    def __init__(self, hour=0, minute=0, second=0):
        self.hour = hour
        self.minute = minute
        self.second = second


# Challenge 1 (Conversions): Time to Seconds
def time_to_seconds(time):
    return time.hour * 3600 + time.minute * 60 + time.second


# Challenge 2 (Conversions): Seconds to Time
def seconds_to_time(seconds):
    seconds = seconds % 86400
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)

    return Time(hours, minutes, seconds)


# Challenge 3 (Pure Functions): Add Times
def add_times(t1, t2):
    total_seconds = time_to_seconds(t1) + time_to_seconds(t2)
    return seconds_to_time(total_seconds)


# Challenge 4 (Modifiers): Increment Time
def increment_time(time, seconds):
    total_seconds = time_to_seconds(time) + seconds
    new_time = seconds_to_time(total_seconds)

    time.hour = new_time.hour
    time.minute = new_time.minute
    time.second = new_time.second

    return None
