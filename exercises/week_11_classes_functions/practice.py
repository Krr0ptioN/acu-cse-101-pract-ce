"""Week 11 Guided Workshop: Classes and Functions.

Think Python: Chapter 16.
Build each example together in class with your instructor / TA.
Replace pass as you go.
"""


class Time:
    """Represents a time of day with hour, minute, and second attributes."""

    def __init__(self, hour=0, minute=0, second=0):
        self.hour = hour
        self.minute = minute
        self.second = second


# 1. Creating Objects: Make Time
# Return a new Time object with the given hour, minute, and second.
# Example: make_time(1, 2, 3) returns a Time with those three attributes.
def make_time(hour, minute, second):
    return Time(hour,minute, second)


# 2. Pure Functions: Convert Time to Seconds
# Return the number of seconds represented by time since midnight.
# Example: time_to_seconds(Time(1, 30, 0)) returns 5400.
def time_to_seconds(time):
    return time.hour * 3600 + time.minute * 60 + time.second


# 3. Pure Functions: Convert Seconds to Time
# Return a new Time for seconds elapsed since midnight. Wrap after 24 hours.
# Example: seconds_to_time(90061) returns Time(1, 1, 1).
def seconds_to_time(seconds):
    seconds_in_day = 24 * 3600
    seconds = seconds % seconds_in_day

    hour = seconds // 3600
    remaining = seconds % 3600
    minute = remaining // 60
    second = remaining % 60

    return Time (hour, minute, second)


# 4. Pure Functions: Add Times
# Return a new Time representing t1 plus t2. Do not modify either argument.
def add_times(t1, t2):
    total_seconds = time_to_seconds(t1) + time_to_seconds(t2)
    return seconds_to_time(total_seconds)


# 5. Modifiers: Increment Time
# Add seconds to time in place, wrapping at midnight. Return None.
# Example: increment_time(Time(23, 59, 50), 20) updates it to 00:00:10.
def increment_time(time, seconds):
    total_seconds = time_to_seconds(time) + seconds
    updated = seconds_to_time(total_seconds)

    time.hour = updated.hour
    time.minute = updated.minute
    time.second = updated. second
    return None
    


if __name__ == "__main__":
    morning = Time(8, 45, 0)
    print("Seconds since midnight:", time_to_seconds(morning))
    print("One hour later:", add_times(morning, Time(1, 0, 0)))
    print("seconds_to_time(90061):" , seconds_to_time(90061))

    late = Time (23, 59, 50)
    increment_time(late, 20)
    print("Incremented late time:" , late)