import pandas as pd
from pathlib import Path

DATA_FILE = Path(__file__).with_name("yellow_tripdata_2015-01.csv")


def explore_data(csv_path: Path, sample_rows: int = 1000) -> None:
    if not csv_path.exists():
        raise FileNotFoundError(f"Data file not found: {csv_path}")

    # Read a sample to inspect dataset schema safely without loading full ~2GB into memory
    print(f"Reading sample ({sample_rows} rows) from {csv_path.name}...\n")
    df = pd.read_csv(csv_path, nrows=sample_rows, low_memory=False)

    print(f"Sample shape: {df.shape}")
    print("\nColumns:")
    print(df.columns.tolist())

    print("\nFirst 5 rows:")
    print(df.head(5))

    print("\nData types:")
    print(df.dtypes)

    print("\nMissing values in sample:")
    print(df.isnull().sum())

    print("\nSummary statistics:")
    print(df.describe(include="all"))


if __name__ == "__main__":
    explore_data(DATA_FILE)
