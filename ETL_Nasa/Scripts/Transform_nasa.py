import json
from pathlib import Path
import pandas as pd

# Input directory (NASA raw JSON data)
RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"

# Output directory for processed CSV
staged_dir = Path(__file__).resolve().parents[1] / "data" / "staged"
staged_dir.mkdir(parents=True, exist_ok=True)


def load_latest_raw_file():
    """Loads the latest JSON file from /data/raw."""
    json_files = list(RAW_DIR.glob("nasa_apod_*.json"))
    if not json_files:
        raise FileNotFoundError("No NASA raw JSON files found in /data/raw. Run extract first.")

    latest_file = max(json_files, key=lambda f: f.stat().st_mtime)
    print(f"Processing latest raw file: {latest_file}")

    with open(latest_file, "r") as f:
        return json.load(f), latest_file.stem


def transform_nasa_data():
    """Transforms NASA APOD raw JSON → tabular cleaned CSV."""
    data, filename_stem = load_latest_raw_file()

    # If only one record, wrap in list to make dataframe consistent
    if isinstance(data, dict):
        data = [data]

    df = pd.json_normalize(data)

    # Select useful columns (only if they exist)
    keep_cols = [
      
        "date",
        "title",
        "explanation",
        "media_type",
        "url",
        "hdurl"
    ]
    keep_cols = [c for c in keep_cols if c in df.columns]
    df = df[keep_cols].copy()

    # Cleaning
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"], errors="coerce")

    for col in ["title", "explanation"]:
        if col in df.columns:
            df[col] = df[col].fillna("").str.strip()

    # Output CSV file
    output_file = staged_dir / f"{filename_stem.replace('nasa_apod', 'nasa_cleaned')}.csv"
    df.to_csv(output_file, index=False)
    print(f"Transformed data saved to: {output_file}")

    return output_file


if __name__ == "__main__":
    transform_nasa_data()
