"""Week 09 Graded Challenges: File Reading, Writing and Exceptions.

Complete the four functions below. Replace pass with your code.
Return results; do not use input().
Keep names and parameters unchanged so the automated tests can call them.
"""


# Challenge 1 (File Reading): Count Lines
# Return the total number of lines in the text file at filepath (UTF-8).
def count_lines(filepath):
    with open(filepath, "r", encoding="utf-8") as file:
        return len(file.readlines())


# Challenge 2 (File Writing): Write Numbered Lines
# Write each string in lines to filepath, numbered starting from 1.
def write_numbered_lines(filepath, lines):
    with open(filepath, "w", encoding="utf-8") as file:
        for number, text in enumerate(lines, start=1):
            file.write(f"{number}. {text}\n")


# Challenge 3 (Searching Files): Find Matching Lines
# Return matching lines without trailing newlines, case-insensitively.
def find_matching_lines(filepath, keyword):
    result = []

    with open(filepath, "r", encoding="utf-8") as file:
        for line in file:
            if keyword.lower() in line.lower():
                result.append(line.rstrip("\n"))

    return result


# Challenge 4 (Exception Handling): Safe Read Integer
# Return the integer from filepath or default if an error occurs.
def safe_read_int(filepath, default=0):
    try:
        with open(filepath, "r", encoding="utf-8") as file:
            return int(file.read().strip())
    except (FileNotFoundError, ValueError):
        return default
