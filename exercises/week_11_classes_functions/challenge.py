
class Time:
    """Represents a time of day with hour, minute, and second attributes."""

    def __init__(self, hour=0, minute=0, second=0):
        self.hour = hour
        self.minute = minute
        self.second = second


def time_to_seconds(time):
    return time.hour * 3600 + time.minute * 60 + time.second


def seconds_to_time(seconds):
    seconds %= 24 * 60 * 60

    hour, remaining_seconds = divmod(seconds, 3600)
    minute, second = divmod(remaining_seconds, 60)

    return Time(hour, minute, second)


def add_times(t1, t2):
    total_seconds = time_to_seconds(t1) + time_to_seconds(t2)
    return seconds_to_time(total_seconds)


def increment_time(time, seconds):
    updated_time = seconds_to_time(
        time_to_seconds(time) + seconds
    )

    time.hour = updated_time.hour
    time.minute = updated_time.minute
    time.second = updated_time.second
