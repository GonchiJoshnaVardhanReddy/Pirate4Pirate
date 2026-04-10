import io
import unittest
from contextlib import redirect_stdout

from main import analyze_log, print_advice


class TestMainPipeline(unittest.TestCase):
    def test_analyze_log_structure_and_category(self):
        result = analyze_log("SQL injection attempt detected from IP 192.168.1.10")
        self.assertEqual(result["category"], "web_attacks")
        self.assertIn("scenario_description", result)
        self.assertIn("solution", result)
        self.assertIn("impact", result)
        self.assertIn("detection_method", result)

    def test_analyze_log_with_brute_ssh_maps_to_authentication(self):
        result = analyze_log("Multiple brute login attempts over SSH from 10.10.2.41")
        self.assertEqual(result["category"], "authentication")

    def test_print_advice_outputs_sections(self):
        stream = io.StringIO()
        with redirect_stdout(stream):
            print_advice("portscan detected against internal subnet")

        output = stream.getvalue()
        self.assertIn("Attack category detected:", output)
        self.assertIn("Explanation:", output)
        self.assertIn("Impact:", output)
        self.assertIn("Solution:", output)
        self.assertIn("Detection Method:", output)


if __name__ == "__main__":
    unittest.main()
