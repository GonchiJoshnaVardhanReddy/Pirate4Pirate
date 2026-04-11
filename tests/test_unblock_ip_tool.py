import subprocess
import unittest
from unittest.mock import patch

from tools.unblock_ip_tool import unblock_ip


class TestUnblockIPTool(unittest.TestCase):
    @patch("tools.unblock_ip_tool.raw_unblock_ip")
    def test_unblock_ip_executes(self, mock_raw_unblock_ip):
        completed = subprocess.CompletedProcess(args=["echo"], returncode=0)
        mock_raw_unblock_ip.return_value = completed

        result = unblock_ip("10.10.2.41", dry_run=False)

        self.assertTrue(result["executed"])
        self.assertEqual(result["status"], "executed")
        self.assertEqual(result["ip"], "10.10.2.41")
        mock_raw_unblock_ip.assert_called_once_with("10.10.2.41", dry_run=False)

    @patch("tools.unblock_ip_tool.raw_unblock_ip")
    def test_unblock_ip_dry_run(self, mock_raw_unblock_ip):
        mock_raw_unblock_ip.return_value = "iptables -D INPUT -s 10.10.2.41 -j DROP"

        result = unblock_ip("10.10.2.41", dry_run=True)

        self.assertFalse(result["executed"])
        self.assertEqual(result["status"], "dry_run")
        self.assertIn("iptables -D INPUT -s 10.10.2.41 -j DROP", result["command"])
        mock_raw_unblock_ip.assert_called_once_with("10.10.2.41", dry_run=True)


if __name__ == "__main__":
    unittest.main()
