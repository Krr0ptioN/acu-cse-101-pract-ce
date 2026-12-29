"""Complete the three functions. Return results; do not use input().

Keep names and parameters unchanged. No imports are needed.
"""


# 1. Use if / elif / else: below 10 → "cold", 10–25 → "warm", above 25 → "hot".
# temperature is a number; both 10 and 25 are warm.
def describe_temperature(temperature):
    if temperature < 10:
        return "cold"
    elif 10 <= temperature <= 25:
        return "warm"
    else:
        return "hot"
C=37
gimme_da_C=describe_temperature(C)
print(gimme_da_C)

# 2. Use a loop to count even positive integers from 1 through n.
# n is non-negative. Examples: 0 → 0, 5 → 2, 6 → 3.
def count_evens(n):
    count = 0
    for number in range(1, n + 1):
        if number % 2 == 0:
            count += 1
    return count

n = 87656
even_count = count_evens(n)
print(even_count)


# 3. Count the integer divisions by 2 needed to reach 1.
def halve_until_one(n):
    count = 0
    while n > 1:
        n = n // 2
        count += 1
    return count

# 4. Use recursion to return 2 raised to power n, without ** or pow().
# n is a small non-negative integer. Examples: 0 → 1, 3 → 8.
def power_of_two(n):
    if n == 0:
        return 1
    else:
        return 2 * power_of_two(n - 1)
print(power_of_two(3))
 