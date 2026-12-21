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
# Return elapsed seconds since midnight for time.
# Example: time_to_seconds(Time(1, 30, 0)) returns 5400.
def time_to_seconds(time):
    minutes = time.hour * 60 + time.minute
    result = minutes * 60 + time.second
    print(result)
    return result

time_to_seconds(Time(1, 30, 0))


# Challenge 2 (Conversions): Seconds to Time
# Return a NEW Time for seconds elapsed since midnight. Wrap at 24 hours.
# Example: seconds_to_time(90061) returns Time(1, 1, 1).
def seconds_to_time(seconds):
    seconds = seconds % 86400
    minutes, second = divmod(seconds, 60)
    hour, minute = divmod(minutes, 60)
    result = Time(hour, minute, second)
    print(f"{result.hour:02d}:{result.minute:02d}:{result.second:02d}")
    return result

seconds_to_time(90061)


# Challenge 3 (Pure Functions): Add Times
# Return a new Time representing t1 plus t2, wrapping at midnight.
# Do not modify t1 or t2.
def add_times(t1, t2):
    total = time_to_seconds(t1) + time_to_seconds(t2)
    result = seconds_to_time(total)
    return result

add_times(Time(10, 45, 30), Time(2, 20, 40))


# Challenge 4 (Modifiers): Increment Time
# Add seconds to time in place, wrapping at midnight. Return None.
# Example: increment_time(Time(23, 59, 50), 20) updates it to 00:00:10.
def increment_time(time, seconds):
    total = (time_to_seconds(time) + seconds) % 86400
    minutes, time.second = divmod(total, 60)
    time.hour, time.minute = divmod(minutes, 60)
    print(f"{time.hour:02d}:{time.minute:02d}:{time.second:02d}")
    return None

increment_time(Time(23, 59, 50), 20)