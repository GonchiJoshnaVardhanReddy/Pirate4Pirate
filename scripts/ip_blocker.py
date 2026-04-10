import platform
import subprocess


def build_block_command(ip, platform_name=None):
    system_name = (platform_name or platform.system()).strip().lower()

    if system_name.startswith("win"):
        return (
            f'netsh advfirewall firewall add rule name="Block IP {ip}" '
            f"dir=in action=block remoteip={ip}"
        )
    if system_name == "linux":
        return f"iptables -A INPUT -s {ip} -j DROP"

    raise ValueError(f"Unsupported platform for IP blocking: {platform_name or platform.system()}")


def block_ip(ip, dry_run=True):
    command = build_block_command(ip)
    if dry_run:
        return command

    return subprocess.run(
        command,
        check=True,
        shell=True,
        capture_output=True,
        text=True,
    )
