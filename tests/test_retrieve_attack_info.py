import json
import unittest
from pathlib import Path
from unittest.mock import patch

from rag_engine.retrieve_attack_info import retrieve_attack_info


class TestRetrieveAttackInfo(unittest.TestCase):
    def test_retrieve_attack_info_for_known_log(self):
        result = retrieve_attack_info("SQL injection attempt detected from 192.168.1.10")
        self.assertTrue(result["scenario_description"])
        self.assertTrue(result["solution"])
        self.assertTrue(result["impact"])
        self.assertTrue(result["detection_method"])

    def test_retrieve_attack_info_unknown_fallback(self):
        result = retrieve_attack_info("printer toner is low")
        self.assertIn("No exact knowledge entry", result["scenario_description"])
        self.assertTrue(result["solution"])
        self.assertTrue(result["impact"])
        self.assertTrue(result["detection_method"])

    def test_retrieve_attack_info_handles_missing_file(self):
        with patch(
            "rag_engine.retrieve_attack_info.KNOWLEDGE_PATH",
            Path("C:\\this\\path\\does_not_exist\\attack_knowledge.json"),
        ):
            result = retrieve_attack_info("sql")
        self.assertIn("No exact knowledge entry", result["scenario_description"])

    def test_retrieve_attack_info_handles_json_decode_error(self):
        decode_error = json.JSONDecodeError("bad json", doc="", pos=0)
        with patch("rag_engine.retrieve_attack_info.json.load", side_effect=decode_error):
            result = retrieve_attack_info("sql")
        self.assertIn("No exact knowledge entry", result["scenario_description"])


if __name__ == "__main__":
    unittest.main()
