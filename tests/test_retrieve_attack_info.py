import json
import unittest
import importlib
from pathlib import Path
from unittest.mock import patch

retrieve_attack_info_module = importlib.import_module("rag_engine.retrieve_attack_info")
from rag_engine.retrieve_attack_info import retrieve_attack_info


class TestRetrieveAttackInfo(unittest.TestCase):
    def setUp(self):
        self._clear_cache()

    def tearDown(self):
        self._clear_cache()

    @staticmethod
    def _clear_cache():
        loader = getattr(retrieve_attack_info_module, "_load_knowledge_entries", None)
        if loader is not None and hasattr(loader, "cache_clear"):
            loader.cache_clear()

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

    def test_retrieve_attack_info_recovers_after_initial_load_failure(self):
        decode_error = json.JSONDecodeError("bad json", doc="", pos=0)
        knowledge_entries = [
            {
                "title": "SQL injection",
                "attack_type": "web attack",
                "scenario_description": "A SQL attack scenario",
                "solution": "Apply parameterized queries",
                "impact": "Sensitive data exposure",
                "detection_method": "WAF and DB logs",
            }
        ]
        with patch(
            "rag_engine.retrieve_attack_info.json.load",
            side_effect=[decode_error, knowledge_entries],
        ) as mock_load:
            first = retrieve_attack_info("sql attack seen in logs")
            second = retrieve_attack_info("sql attack seen in logs")

        self.assertIn("No exact knowledge entry", first["scenario_description"])
        self.assertEqual(second["scenario_description"], "A SQL attack scenario")
        self.assertEqual(mock_load.call_count, 2)

    def test_retrieve_attack_info_loads_knowledge_once_with_cache(self):
        knowledge_entries = [
            {
                "title": "SQL injection",
                "attack_type": "web attack",
                "scenario_description": "A SQL attack scenario",
                "solution": "Apply parameterized queries",
                "impact": "Sensitive data exposure",
                "detection_method": "WAF and DB logs",
            }
        ]
        with patch("rag_engine.retrieve_attack_info.json.load", return_value=knowledge_entries) as mock_load:
            first = retrieve_attack_info("sql attack seen in logs")
            second = retrieve_attack_info("sql attempt repeated")

        self.assertEqual(mock_load.call_count, 1)
        self.assertEqual(first["scenario_description"], second["scenario_description"])

    def test_retrieve_attack_info_handles_non_list_json_structure(self):
        with patch("rag_engine.retrieve_attack_info.json.load", return_value={"title": "sql"}):
            result = retrieve_attack_info("sql")
        self.assertIn("No exact knowledge entry", result["scenario_description"])

    def test_retrieve_attack_info_handles_non_dict_entries(self):
        with patch("rag_engine.retrieve_attack_info.json.load", return_value=["invalid-entry"]):
            result = retrieve_attack_info("sql")
        self.assertIn("No exact knowledge entry", result["scenario_description"])


if __name__ == "__main__":
    unittest.main()
