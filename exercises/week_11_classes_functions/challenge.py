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



SECONDS_PER_DAY = 24 * 60 * 60

# Challenge 1 (Conversions): Time to Seconds
# Return elapsed seconds since midnight for time.
# Example: time_to_seconds(Time(1, 30, 0)) returns 5400.
def time_to_seconds(time):
    # TODO: Convert hours, minutes, and seconds into total
    return time.hour * 3600 + time.minute * 60 + time.second


# Challenge 2 (Conversions): Seconds to Time
# Return a NEW Time for seconds elapsed since midnight. Wrap at 24 hours.
# Example: seconds_to_time(90061) returns Time(1, 1, 1).
def seconds_to_time(seconds):
    # TODO: Use divmod to separate hours, minutes, and seconds
    day_seconds = seconds % SECONDS_PER_DAY
    hours, remainder = divmod(day_seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    return Time(hours, minutes, secs)

   


# Challenge 3 (Pure Functions): Add Times
# Return a new Time representing t1 plus t2, wrapping at midnight.
# Do not modify t1 or t2.
def add_times(t1, t2):
    # TODO: Convert to seconds, add, then return a new Time.
    SECONDS_PER_DAY = 24 * 60 * 60
    seconds1 = t1.hour * 3600 + t1.minute * 60 + t1.second
    seconds2 = t2.hour * 3600 + t2.minute * 60 + t2.second
    total = (seconds1 + seconds2) % SECONDS_PER_DAY
    minutes, second = divmod(total, 60)
    hour, minute = divmod(minutes, 60)
    return Time(hour, minute, second)




# Challenge 4 (Modifiers): Increment Time
# Add seconds to time in place, wrapping at midnight. Return None.
# Example: increment_time(Time(23, 59, 50), 20) updates it to 00:00:10.
def increment_time(time, seconds):
    # TODO: Update the existing object's attributes; do not replace the object.
    # Convert the whole time to seconds since midnight, then add
    total = time.hour * 3600 + time.minute * 60 + time.second + seconds

    # Wrap around at midnight (24 * 60 * 60 = 86400 seconds in a day)
    total = total % 86400

    # Convert back into hours, minutes, seconds, updating the object in place
    minutes, time.second = divmod(total, 60)
    time.hour, time.minute = divmod(minutes, 60)