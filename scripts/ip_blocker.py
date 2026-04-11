import ipaddress
import platform
import subprocess


def _parse_ip_address(ip):
    try:
        return ipaddress.ip_address(str(ip).strip())
    except ValueError as error:
        raise ValueError(f"Invalid IP address: {ip}") from error


def build_block_command_args(ip, platform_name=None):
    parsed_ip = _parse_ip_address(ip)
    safe_ip = str(parsed_ip)
    system_name = (platform_name or platform.system()).strip().lower()

    if system_name.startswith("win"):
        return [
            "netsh",
            "advfirewall",
            "firewall",
            "add",
            "rule",
            f"name=Block IP {safe_ip}",
            "dir=in",
            "action=block",
            f"remoteip={safe_ip}",
        ]
    if system_name == "linux":
        command_name = "ip6tables" if parsed_ip.version == 6 else "iptables"
        return [command_name, "-A", "INPUT", "-s", safe_ip, "-j", "DROP"]

    raise ValueError(f"Unsupported platform for IP blocking: {platform_name or platform.system()}")


def build_unblock_command_args(ip, platform_name=None):
    parsed_ip = _parse_ip_address(ip)
    safe_ip = str(parsed_ip)
    system_name = (platform_name or platform.system()).strip().lower()

    if system_name.startswith("win"):
        return [
            "netsh",
            "advfirewall",
            "firewall",
            "delete",
            "rule",
            f"name=Block IP {safe_ip}",
            "dir=in",
            f"remoteip={safe_ip}",
        ]
    if system_name == "linux":
        command_name = "ip6tables" if parsed_ip.version == 6 else "iptables"
        return [command_name, "-D", "INPUT", "-s", safe_ip, "-j", "DROP"]

    raise ValueError(f"Unsupported platform for IP blocking: {platform_name or platform.system()}")


def build_block_command(ip, platform_name=None):
    parsed_ip = _parse_ip_address(ip)
    safe_ip = str(parsed_ip)
    system_name = (platform_name or platform.system()).strip().lower()

    if system_name.startswith("win"):
        return (
            f'netsh advfirewall firewall add rule name="Block IP {safe_ip}" '
            f"dir=in action=block remoteip={safe_ip}"
        )
    if system_name == "linux":
        command_name = "ip6tables" if parsed_ip.version == 6 else "iptables"
        return f"{command_name} -A INPUT -s {safe_ip} -j DROP"

    raise ValueError(f"Unsupported platform for IP blocking: {platform_name or platform.system()}")


def build_unblock_command(ip, platform_name=None):
    parsed_ip = _parse_ip_address(ip)
    safe_ip = str(parsed_ip)
    system_name = (platform_name or platform.system()).strip().lower()

    if system_name.startswith("win"):
        return (
            f'netsh advfirewall firewall delete rule name="Block IP {safe_ip}" '
            f"dir=in remoteip={safe_ip}"
        )
    if system_name == "linux":
        command_name = "ip6tables" if parsed_ip.version == 6 else "iptables"
        return f"{command_name} -D INPUT -s {safe_ip} -j DROP"

    raise ValueError(f"Unsupported platform for IP blocking: {platform_name or platform.system()}")


def block_ip(ip, dry_run=True):
    command = build_block_command(ip)
    if dry_run:
        return command

    command_args = build_block_command_args(ip)
    return subprocess.run(
        command_args,
        check=True,
        capture_output=True,
        text=True,
    )


def unblock_ip(ip, dry_run=True):
    command = build_unblock_command(ip)
    if dry_run:
        return command

    command_args = build_unblock_command_args(ip)
    return subprocess.run(
        command_args,
        check=True,
        capture_output=True,
        text=True,
    )
