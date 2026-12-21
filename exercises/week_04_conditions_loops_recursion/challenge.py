"""Complete the four functions. Return results; do not use input().

Keep names and parameters unchanged. No imports are needed.
"""


# 1. Conditions
def describe_temperature(temperature):
    if temperature < 10:
        result = "cold"
    elif temperature <= 25:
        result = "warm"
    else:
        result = "hot"
    print(result)
    return result

describe_temperature(5)
describe_temperature(15)
describe_temperature(30)


# 2. For Loop
def count_evens(n):
    count = 0
    for i in range(1, n + 1):
        if i % 2 == 0:
            count += 1
    print(count)
    return count

count_evens(5)


# 3. While Loop
def halve_until_one(n):
    steps = 0
    while n > 1:
        n = n // 2
        steps += 1
    print(steps)
    return steps

halve_until_one(16)


# 4. Recursion
def power_of_two(n):
    if n == 0:
        result = 1
    else:
        result = 2 * power_of_two(n - 1)
    print(result)
    return result

power_of_two(3)