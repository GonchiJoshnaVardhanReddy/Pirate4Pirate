import os
import json

DATASET_PATH = "datasets"

ATTACK_MAP = {
    "dos": "network_attacks",
    "ddos": "network_attacks",
    "portscan": "network_attacks",

    "ssh": "authentication",
    "ftp": "authentication",

    "sql": "web_attacks",
    "xss": "web_attacks",
    "brute": "web_attacks",

    "botnet": "malware",
    "heartbleed": "malware"
}


def route_attack(log_text):

    log_text = log_text.lower()

    for keyword in ATTACK_MAP:
        if keyword in log_text:
            return ATTACK_MAP[keyword]

    return "unknown"