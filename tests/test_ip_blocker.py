import subprocess
import unittest
from unittest.mock import patch

from scripts.ip_blocker import block_ip, build_block_command, unblock_ip


class TestIPBlocker(unittest.TestCase):
    def test_build_block_command_windows(self):
        command = build_block_command("192.168.0.15", platform_name="Windows")
        self.assertEqual(
            command,
            'netsh advfirewall firewall add rule name="Block IP 192.168.0.15" dir=in action=block remoteip=192.168.0.15',
        )

    def test_build_block_command_linux(self):
        command = build_block_command("10.0.0.8", platform_name="Linux")
        self.assertEqual(command, "iptables -A INPUT -s 10.0.0.8 -j DROP")

    @patch("scripts.ip_blocker.platform.system", return_value="Windows")
    def test_build_block_command_uses_current_platform_when_not_provided(self, mock_platform):
        command = build_block_command("172.16.5.9")
        self.assertIn("netsh", command)
        mock_platform.assert_called_once_with()

    def test_build_block_command_unsupported_platform_raises(self):
        with self.assertRaises(ValueError):
            build_block_command("8.8.8.8", platform_name="Darwin")

    def test_build_block_command_rejects_invalid_ip(self):
        with self.assertRaises(ValueError):
            build_block_command("1.2.3.4; whoami", platform_name="Linux")

    @patch("scripts.ip_blocker.platform.system", return_value="Windows")
    @patch("scripts.ip_blocker.subprocess.run")
    def test_block_ip_dry_run_returns_command_without_execution(self, mock_run, _mock_platform):
        command = block_ip("192.168.1.1", dry_run=True)
        self.assertEqual(
            command,
            'netsh advfirewall firewall add rule name="Block IP 192.168.1.1" dir=in action=block remoteip=192.168.1.1',
        )
        mock_run.assert_not_called()

    @patch("scripts.ip_blocker.platform.system", return_value="Linux")
    @patch("scripts.ip_blocker.subprocess.run")
    def test_block_ip_executes_command_when_not_dry_run(self, mock_run, _mock_platform):
        expected_command = ["iptables", "-A", "INPUT", "-s", "1.2.3.4", "-j", "DROP"]
        completed = subprocess.CompletedProcess(args=expected_command, returncode=0)
        mock_run.return_value = completed

        result = block_ip("1.2.3.4", dry_run=False)

        self.assertIs(result, completed)
        mock_run.assert_called_once_with(
            expected_command,
            check=True,
            capture_output=True,
            text=True,
        )

    @patch("scripts.ip_blocker.platform.system", return_value="Linux")
    @patch("scripts.ip_blocker.subprocess.run")
    def test_unblock_ip_dry_run_returns_command_without_execution(self, mock_run, _mock_platform):
        command = unblock_ip("192.168.1.1", dry_run=True)
        self.assertEqual(command, "iptables -D INPUT -s 192.168.1.1 -j DROP")
        mock_run.assert_not_called()

    @patch("scripts.ip_blocker.platform.system", return_value="Linux")
    @patch("scripts.ip_blocker.subprocess.run")
    def test_unblock_ip_executes_command_when_not_dry_run(self, mock_run, _mock_platform):
        expected_command = ["iptables", "-D", "INPUT", "-s", "1.2.3.4", "-j", "DROP"]
        completed = subprocess.CompletedProcess(args=expected_command, returncode=0)
        mock_run.return_value = completed

        result = unblock_ip("1.2.3.4", dry_run=False)

        self.assertIs(result, completed)
        mock_run.assert_called_once_with(
            expected_command,
            check=True,
            capture_output=True,
            text=True,
        )


if __name__ == "__main__":
    unittest.main()
