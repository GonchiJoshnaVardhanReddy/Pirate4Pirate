import subprocess
import unittest
from unittest.mock import patch

from tools.block_ip_tool import block_ip


class TestBlockIPTool(unittest.TestCase):
    @patch("tools.block_ip_tool.raw_block_ip")
    def test_block_ip_executes_for_high_or_critical(self, mock_raw_block_ip):
        completed = subprocess.CompletedProcess(args=["echo"], returncode=0)
        mock_raw_block_ip.return_value = completed

        high_result = block_ip("1.2.3.4", severity="HIGH", dry_run=False)
        critical_result = block_ip("1.2.3.4", severity="CRITICAL", dry_run=False)

        self.assertTrue(high_result["executed"])
        self.assertTrue(critical_result["executed"])
        self.assertEqual(mock_raw_block_ip.call_count, 2)

    @patch("tools.block_ip_tool.raw_block_ip")
    def test_block_ip_skips_low_and_medium(self, mock_raw_block_ip):
        medium_result = block_ip("1.2.3.4", severity="MEDIUM", dry_run=False)
        low_result = block_ip("1.2.3.4", severity="LOW", dry_run=False)

        self.assertFalse(medium_result["executed"])
        self.assertFalse(low_result["executed"])
        mock_raw_block_ip.assert_not_called()


if __name__ == "__main__":
    unittest.main()
