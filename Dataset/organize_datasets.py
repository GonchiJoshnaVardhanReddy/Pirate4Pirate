import os
import shutil

# Folder where your datasets currently exist
SOURCE_DIR = "."

# New tree structure root
TARGET_DIR = "datasets"

# Mapping dataset names to folders
dataset_structure = {
    "knowledge": [
        "attack_knowledge.json"
    ],

    "network_attacks": [
        "dos_hulk.csv",
        "dos_slowloris.csv",
        "dos_slowhttptest.csv",
        "dos_golden_eye.csv",
        "ddos_loit.csv",
        "portscan.csv"
    ],

    "authentication": [
        "ssh_patator-new.csv",
        "ftp_patator.csv"
    ],

    "web_attacks": [
        "web_sql_injection.csv",
        "web_xss.csv",
        "web_brute_force.csv"
    ],

    "malware": [
        "botnet_ares.csv",
        "heartbleed.csv"
    ],

    "benign": [
        "monday_benign.csv",
        "tuesday_benign.csv",
        "wednesday_benign.csv",
        "thursday_benign.csv",
        "friday_benign.csv"
    ]
}

# Create folder structure
for folder in dataset_structure:
    os.makedirs(os.path.join(TARGET_DIR, folder), exist_ok=True)

# Move files
for folder, files in dataset_structure.items():
    for file in files:
        source_path = os.path.join(SOURCE_DIR, file)
        target_path = os.path.join(TARGET_DIR, folder, file)

        if os.path.exists(source_path):
            shutil.move(source_path, target_path)
            print(f"Moved {file} → {folder}/")
        else:
            print(f"Skipped (not found): {file}")

print("\nDataset organization complete ✅")