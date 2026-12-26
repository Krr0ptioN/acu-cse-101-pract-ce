class Time:

    def __init__(self, hour=0, minute=0, second=0):
        self.hour = hour
        self.minute = minute
        self.second = second


# Challenge 1 (Conversions): Time to Seconds
def time_to_seconds(time):
    return time.hour * 3600 + time.minute * 60 + time.second


# Challenge 2 (Conversions): Seconds to Time
def seconds_to_time(seconds):
    seconds %= 24 * 3600
    minutes, second = divmod(seconds, 60)
    hour, minute = divmod(minutes, 60)
    return Time(hour, minute, second)


# Challenge 3 (Pure Functions): Add Times
def add_times(t1, t2):
    total = time_to_seconds(t1) + time_to_seconds(t2)
    return seconds_to_time(total)


# Challenge 4 (Modifiers): Increment Time
def increment_time(time, seconds):
    total = time_to_seconds(time) + seconds
    updated = seconds_to_time(total)
    time.hour = updated.hour
    time.minute = updated.minute
    time.second = updated.second
