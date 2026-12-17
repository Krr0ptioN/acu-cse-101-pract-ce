
def count_vowels(word):
    vowels = "aeiou"
    return sum(1 for character in word.lower() if character in vowels)


def filter_positives(numbers):
    return [number for number in numbers if number > 0]


def min_max(numbers):
    return (min(numbers), max(numbers))


def count_characters(text):
    counts = {}

    for character in text:
        counts[character] = counts.get(character, 0) + 1

    return counts
