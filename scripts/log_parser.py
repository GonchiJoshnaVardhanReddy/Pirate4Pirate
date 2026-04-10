from pathlib import Path


def parse_log_lines(lines):
    parsed_lines = []
    for line in lines:
        stripped_line = line.strip()
        if stripped_line:
            parsed_lines.append(stripped_line)
    return parsed_lines


def parse_log_file(path):
    log_path = Path(path)
    with log_path.open("r", encoding="utf-8") as log_file:
        return parse_log_lines(log_file)
