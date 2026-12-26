# Challenge 1 (File Reading): Count Lines
def count_lines(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        return sum(1 for _ in f)


# Challenge 2 (File Writing): Write Numbered Lines
def write_numbered_lines(filepath, lines):
    with open(filepath, "w", encoding="utf-8") as f:
        for number, text in enumerate(lines, start=1):
            f.write(f"{number}. {text}\n")


# Challenge 3 (Searching Files): Find Matching Lines
def find_matching_lines(filepath, keyword):
    matches = []
    target = keyword.lower()
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            clean_line = line.rstrip("\r\n")
            if target in clean_line.lower():
                matches.append(clean_line)
    return matches


# Challenge 4 (Exception Handling): Safe Read Integer
def safe_read_int(filepath, default=0):
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return int(f.read().strip())
    except (FileNotFoundError, ValueError):
        return default
