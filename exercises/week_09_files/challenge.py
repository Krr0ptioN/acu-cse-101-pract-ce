"""Week 09 Graded Challenges: File Reading, Writing and Exceptions.

Complete the four functions below. Replace pass with your code.
Return results; do not use input().
Keep names and parameters unchanged so the automated tests can call them.
"""


# Challenge 1 (File Reading): Count Lines
# Return the total number of lines in the text file at filepath (UTF-8).
# Return 0 for an empty file.
# Example: a file containing "a\nb\nc\n" returns 3
def count_lines(filepath):
    # TODO: Open filepath and return the total number of lines
    with open(filepath, "r", encoding="utf-8") as f:
        return sum(1 for _ in f)


# Challenge 2 (File Writing): Write Numbered Lines
# Write each string in lines to filepath (UTF-8), numbered starting from 1
# in the format "{number}. {text}\n".
# Example: write_numbered_lines(path, ["apple", "banana"]) writes:
#   1. apple
#   2. banana
def write_numbered_lines(filepath, lines):
    # TODO: Write numbered lines to filepath
    with open(filepath, "w", encoding="utf-8") as f:
        for i, text in enumerate(lines, start=1):
            f.write(f"{i}. {text}\n")


# Challenge 3 (Searching Files): Find Matching Lines
# Read filepath (UTF-8) and return a list of lines (without trailing newlines)
# that contain keyword, matching case-insensitively.
# Preserve original order and original casing of each matching line.
# Example: searching "python" in ["Hello\n", "Python 3\n", "learn python\n"]
#          returns ["Python 3", "learn python"]
def find_matching_lines(filepath, keyword):
    # TODO: Return matching lines stripped of trailing newlines
    matches = []
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            clean_line = line.rstrip("\r\n")
            if keyword.lower() in clean_line.lower():
                matches.append(clean_line)
    return matches


# Challenge 4 (Exception Handling): Safe Read Integer
# Read the text from filepath (UTF-8), strip whitespace, and return it as an int.
# If the file does not exist (FileNotFoundError) or its content cannot be
# converted to an int (ValueError), return default.
# Examples: file containing " 42 \n" returns 42
#           missing file returns default
#           file containing "hello" returns default
def safe_read_int(filepath, default=0):
    # TODO: Safely read and parse an integer from filepath
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return int(f.read().strip())
    except (FileNotFoundError, ValueError):
        return default


if __name__ == "__main__":
    import os
    import tempfile

    with tempfile.TemporaryDirectory() as tmpdir:
        test_file = os.path.join(tmpdir, "sample.txt")
        write_numbered_lines(test_file, ["Hello", "Python 3", "learn python"])
        print("Line count:", count_lines(test_file))
        print("Matches:", find_matching_lines(test_file, "python"))
        print("Safe int (missing):", safe_read_int("olmayan_dosya.txt", default=-1))