import tempfile
import unittest
from pathlib import Path

from scripts.log_parser import parse_log_file, parse_log_lines


class TestLogParser(unittest.TestCase):
    def test_parse_log_lines_ignores_empty_and_whitespace(self):
        lines = ["first event\n", "\n", "   ", " second event  ", "\tthird event\t"]
        parsed = parse_log_lines(lines)
        self.assertEqual(parsed, ["first event", "second event", "third event"])

    def test_parse_log_file_reads_and_parses_lines(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            log_path = Path(tmp_dir) / "events.log"
            log_path.write_text("alpha\n\n beta \n\t\n", encoding="utf-8")

            parsed = parse_log_file(log_path)

        self.assertEqual(parsed, ["alpha", "beta"])


if __name__ == "__main__":
    unittest.main()
