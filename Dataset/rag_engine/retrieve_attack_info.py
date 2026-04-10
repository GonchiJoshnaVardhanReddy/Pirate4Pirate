import json

KNOWLEDGE_FILE = "datasets/knowledge/attack_knowledge.json"


def get_attack_info(attack_name):

    with open(KNOWLEDGE_FILE, "r") as f:
        data = json.load(f)

    for entry in data:

        if attack_name.lower() in entry["title"].lower():
            return entry

    return None