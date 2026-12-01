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
    seconds %= 24 * 60 * 60
    hours, seconds = divmod(seconds, 60 * 60)
    minutes, seconds = divmod(seconds, 60)
    return Time(hours, minutes, seconds)


# Challenge 3 (Pure Functions): Add Times
# Return a new Time representing t1 plus t2, wrapping at midnight.
# Do not modify t1 or t2.
def add_times(t1, t2):
    # TODO: Convert to seconds, add, then return a new Time.
    return seconds_to_time(time_to_seconds(t1) + time_to_seconds(t2))


# Challenge 4 (Modifiers): Increment Time
# Add seconds to time in place, wrapping at midnight. Return None.
# Example: increment_time(Time(23, 59, 50), 20) updates it to 00:00:10.
def increment_time(time, seconds):
    # TODO: Update the existing object's attributes; do not replace the object.
    updated_time = seconds_to_time(time_to_seconds(time) + seconds)
    time.hour = updated_time.hour
    time.minute = updated_time.minute
    time.second = updated_time.second


if __name__ == "__main__":
    morning = Time(1, 30, 0)
    print("1. Time to seconds:", time_to_seconds(morning))

    converted = seconds_to_time(90061)
    print(
        "2. Seconds to time:",
        f"{converted.hour:02}:{converted.minute:02}:{converted.second:02}",
    )

    total = add_times(Time(1, 45, 30), Time(2, 20, 40))
    print("3. Add times:", f"{total.hour:02}:{total.minute:02}:{total.second:02}")

    end_of_day = Time(23, 59, 50)
    increment_time(end_of_day, 20)
    print(
        "4. Increment across midnight:",
        f"{end_of_day.hour:02}:{end_of_day.minute:02}:{end_of_day.second:02}",
    )
