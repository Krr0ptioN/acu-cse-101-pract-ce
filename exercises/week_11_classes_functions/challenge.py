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
    # TODO: Convert hours, minutes, and seconds into total seconds.
    return time.hour * 3600 + time.minute * 60 + time.second


# Challenge 2 (Conversions): Seconds to Time
# Return a NEW Time for seconds elapsed since midnight. Wrap at 24 hours.
# Example: seconds_to_time(90061) returns Time(1, 1, 1).
def seconds_to_time(seconds):
    # TODO: Use divmod to separate hours, minutes, and seconds.
    seconds = seconds % (24 * 3600)
    minutes, second = divmod(seconds, 60)
    hour, minute = divmod(minutes, 60)
    return Time(hour, minute, second)


# Challenge 3 (Pure Functions): Add Times
# Return a new Time representing t1 plus t2, wrapping at midnight.
# Do not modify t1 or t2.
def add_times(t1, t2):
    # TODO: Convert to seconds, add, then return a new Time.
    total_seconds = time_to_seconds(t1) + time_to_seconds(t2)
    return seconds_to_time(total_seconds)


# Challenge 4 (Modifiers): Increment Time
# Add seconds to time in place, wrapping at midnight. Return None.
# Example: increment_time(Time(23, 59, 50), 20) updates it to 00:00:10.
def increment_time(time, seconds):
    # TODO: Update the existing object's attributes; do not replace the object.
    total_seconds = time_to_seconds(time) + seconds
    updated = seconds_to_time(total_seconds)
    time.hour = updated.hour
    time.minute = updated.minute
    time.second = updated.second


if __name__ == "__main__":
    print("Time to seconds:", time_to_seconds(Time(1, 30, 0)))
    t = seconds_to_time(90061)
    print(f"Seconds to time: {t.hour:02d}:{t.minute:02d}:{t.second:02d}")
    t_sum = add_times(Time(23, 30, 0), Time(1, 45, 0))
    print(f"Add times: {t_sum.hour:02d}:{t_sum.minute:02d}:{t_sum.second:02d}")
    t_inc = Time(23, 59, 50)
    increment_time(t_inc, 20)
    print(f"Incremented: {t_inc.hour:02d}:{t_inc.minute:02d}:{t_inc.second:02d}")