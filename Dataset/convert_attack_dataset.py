import pandas as pd
import json

df = pd.read_csv("Attack_Dataset.csv")

df.to_json(
    "attack_knowledge.json",
    orient="records",
    indent=2
)

print("Converted successfully")