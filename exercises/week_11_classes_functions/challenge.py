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
    total_seconds = time.hour * 3600 + time.minute * 60 + time.second
    return total_seconds
print(time_to_seconds(Time(1, 30, 0)))



# Challenge 2 (Conversions): Seconds to Time
# Return a NEW Time for seconds elapsed since midnight. Wrap at 24 hours.
# Example: seconds_to_time(90061) returns Time(1, 1, 1).
def seconds_to_time(seconds):
    # TODO: Use divmod to separate hours, minutes, and seconds.
    seconds = seconds % 86400

    hours, remaining_seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(remaining_seconds, 60)

    return Time(hours, minutes, seconds)
time = seconds_to_time(90061)
print(time.hour, time.minute, time.second)


# Challenge 3 (Pure Functions): Add Times
# Return a new Time representing t1 plus t2, wrapping at midnight.
# Do not modify t1 or t2.
def add_times(t1, t2):
    # TODO: Convert to seconds, add, then return a new Time.
    total_seconds = time_to_seconds(t1) + time_to_seconds(t2)
    return seconds_to_time(total_seconds)
t1 = Time(1, 30, 0)
t2 = Time(2, 15, 0)

result = add_times(t1, t2)
print(result.hour, result.minute, result.second)


# Challenge 4 (Modifiers): Increment Time
# Add seconds to time in place, wrapping at midnight. Return None.
# Example: increment_time(Time(23, 59, 50), 20) updates it to 00:00:10.
def increment_time(time, seconds):
    # TODO: Update the existing object's attributes; do not replace the object.
    total_seconds = time_to_seconds(time) + seconds
    new_time = seconds_to_time(total_seconds)

    time.hour = new_time.hour
    time.minute = new_time.minute
    time.second = new_time.second
print(time.hour, time.minute, time.second)

