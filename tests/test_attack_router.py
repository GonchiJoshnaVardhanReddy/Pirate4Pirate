import unittest

from router.attack_router import route_attack


class TestAttackRouter(unittest.TestCase):
    def test_route_attack_category_mapping(self):
        self.assertEqual(route_attack("DoS pattern detected in ingress traffic"), "network_attacks")
        self.assertEqual(route_attack("DDoS flood observed on edge node"), "network_attacks")
        self.assertEqual(route_attack("portscan sweep against internal hosts"), "network_attacks")
        self.assertEqual(route_attack("SSH brute login attempts from 10.0.0.8"), "authentication")
        self.assertEqual(route_attack("ftp login anomaly found"), "authentication")
        self.assertEqual(route_attack("SQL injection payload in request"), "web_attacks")
        self.assertEqual(route_attack("xss script payload reflected"), "web_attacks")
        self.assertEqual(route_attack("brute force against login page"), "web_attacks")
        self.assertEqual(route_attack("botnet beaconing activity identified"), "malware")
        self.assertEqual(route_attack("heartbleed-like tls memory leak"), "malware")

    def test_route_attack_unknown_fallback(self):
        self.assertEqual(route_attack("Daily backup completed successfully"), "unknown")


if __name__ == "__main__":
    unittest.main()
