"""Week 06–08 Graded Challenges: Strings, Lists, Tuples, and Dictionaries.

Complete the four functions below. Replace pass with your code.
Return results; do not use input().
Keep names and parameters unchanged so the automated tests can call them.
"""


# Challenge 1 (Strings): Count Vowels
# Return the total count of vowels in word, case-insensitive.
def count_vowels(word):
    count = 0
    for char in word.lower():
        if char in "aeiou":
            count += 1
    return count


# Challenge 2 (Lists): Filter Positive Numbers
# Return a new list containing only positive numbers.
def filter_positives(numbers):
    result = []
    for number in numbers:
        if number > 0:
            result.append(number)
    return result


# Challenge 3 (Tuples): Minimum and Maximum
# Return a tuple containing the minimum and maximum values.
def min_max(numbers):
    return (min(numbers), max(numbers))


# Challenge 4 (Dictionaries): Character Frequency Count
# Return a dictionary mapping each character to its occurrence count.
def count_characters(text):
    counts = {}
    for char in text:
        if char in counts:
            counts[char] += 1
        else:
            counts[char] = 1
    return counts