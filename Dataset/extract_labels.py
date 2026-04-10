import pandas as pd
import glob

labels = set()

for file in glob.glob("*.csv"):
    try:
        df = pd.read_csv(file, nrows=5)

        print(f"\nChecking file: {file}")
        print("Columns found:", list(df.columns))

    except Exception as e:
        print(f"Skipping {file}: {e}")