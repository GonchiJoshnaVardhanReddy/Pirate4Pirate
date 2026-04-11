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

    def test_retrieve_attack_info_maps_ssh_bruteforce_to_specific_title(self):
        knowledge_entries = [
            {
                "title": "SSH banner grabbing",
                "attack_type": "ssh recon",
                "scenario_description": "Generic SSH banner information.",
                "solution": "Generic SSH hardening.",
                "impact": "Recon signal only.",
                "detection_method": "Observe service probes.",
            },
            {
                "title": "SSH brute force attack",
                "attack_type": "credential attack",
                "scenario_description": "Repeated SSH password attempts detected.",
                "solution": "Disable password auth and enable MFA.",
                "impact": "Potential unauthorized server access.",
                "detection_method": "Repeated failed SSH logins.",
            },
        ]
        with patch("rag_engine.retrieve_attack_info.json.load", return_value=knowledge_entries):
            result = retrieve_attack_info("Multiple brute login attempts over SSH from 10.10.2.41")
        self.assertEqual(result["scenario_description"], "Repeated SSH password attempts detected.")

    def test_retrieve_attack_info_maps_portscan_to_port_scan_title(self):
        knowledge_entries = [
            {
                "title": "Port scan",
                "attack_type": "network reconnaissance",
                "scenario_description": "Attacker scans multiple ports for exposed services.",
                "solution": "Close ports and tighten firewall policy.",
                "impact": "Service exposure for follow-on exploitation.",
                "detection_method": "Burst of probes across sequential ports from one IP.",
            }
        ]
        with patch("rag_engine.retrieve_attack_info.json.load", return_value=knowledge_entries):
            result = retrieve_attack_info("portscan detected against internal subnet")
        self.assertEqual(result["scenario_description"], "Attacker scans multiple ports for exposed services.")

    def test_retrieve_attack_info_phrase_aliases_map_to_expected_titles(self):
        knowledge_entries = [
            {
                "title": "SSH brute force attack",
                "scenario_description": "SSH brute force matched",
                "solution": "SSH brute force solution",
                "impact": "SSH brute force impact",
                "detection_method": "SSH brute force detection",
            },
            {
                "title": "Port scan",
                "scenario_description": "Port scan matched",
                "solution": "Port scan solution",
                "impact": "Port scan impact",
                "detection_method": "Port scan detection",
            },
        ]
        ssh_aliases = ("ssh brute", "brute ssh", "ssh login attempts")
        port_aliases = ("portscan", "port scan", "scan detected")

        with patch("rag_engine.retrieve_attack_info.json.load", return_value=knowledge_entries):
            for phrase in ssh_aliases:
                with self.subTest(phrase=phrase):
                    result = retrieve_attack_info(f"Observed pattern: {phrase}")
                    self.assertEqual(result["scenario_description"], "SSH brute force matched")

            for phrase in port_aliases:
                with self.subTest(phrase=phrase):
                    result = retrieve_attack_info(f"Observed pattern: {phrase}")
                    self.assertEqual(result["scenario_description"], "Port scan matched")

    def test_retrieve_attack_info_maps_ssh_login_failures_to_bruteforce_title(self):
        knowledge_entries = [
            {
                "title": "SSH banner grabbing",
                "attack_type": "ssh recon",
                "scenario_description": "SSH banner exposure details.",
                "solution": "Restrict version disclosure.",
                "impact": "Recon signal.",
                "detection_method": "Service probe telemetry.",
            },
            {
                "title": "SSH brute force attack",
                "attack_type": "credential attack",
                "scenario_description": "Password guessing against SSH credentials.",
                "solution": "Use keys, fail2ban, and MFA.",
                "impact": "Account compromise risk.",
                "detection_method": "Repeated SSH login failures.",
            },
        ]
        with patch("rag_engine.retrieve_attack_info.json.load", return_value=knowledge_entries):
            result = retrieve_attack_info("Multiple SSH login failures from 10.10.2.41")
        self.assertEqual(result["scenario_description"], "Password guessing against SSH credentials.")


if __name__ == "__main__":
    unittest.main()
