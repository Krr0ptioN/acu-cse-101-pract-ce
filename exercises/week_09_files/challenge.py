
def count_lines(filepath):
    with open(filepath, "r", encoding="utf-8") as file:
        return sum(1 for _ in file)


def write_numbered_lines(filepath, lines):
    with open(filepath, "w", encoding="utf-8") as file:
        for number, line in enumerate(lines, start=1):
            file.write(f"{number}. {line}\n")


def find_matching_lines(filepath, keyword):
    matches = []
    keyword = keyword.lower()

    with open(filepath, "r", encoding="utf-8") as file:
        for line in file:
            if keyword in line.lower():
                matches.append(line.rstrip("\r\n"))

    return matches


def safe_read_int(filepath, default=0):
    try:
        with open(filepath, "r", encoding="utf-8") as file:
            return int(file.read().strip())
    except (FileNotFoundError, ValueError):
        return default
