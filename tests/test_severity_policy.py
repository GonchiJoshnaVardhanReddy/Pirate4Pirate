import unittest

from decision_engine.severity_policy import severity_policy


class TestSeverityPolicy(unittest.TestCase):
    def test_expected_category_mappings(self):
        self.assertEqual(severity_policy("web_attacks"), "CRITICAL")
        self.assertEqual(severity_policy("malware"), "CRITICAL")
        self.assertEqual(severity_policy("authentication"), "HIGH")
        self.assertEqual(severity_policy("network_attacks"), "MEDIUM")
        self.assertEqual(severity_policy("unknown"), "LOW")

    def test_unknown_category_defaults_to_low(self):
        self.assertEqual(severity_policy("something_else"), "LOW")


if __name__ == "__main__":
    unittest.main()
