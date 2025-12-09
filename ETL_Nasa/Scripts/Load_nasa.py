import os
import time
from pathlib import Path
import pandas as pd
import requests
from supabase import create_client
from dotenv import load_dotenv

load_dotenv()
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
API_KEY=os.getenv("NASA_API_KEY")
if not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError("Missing SUPABASE_URL or SUPABASE_KEY in .env")
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

BASE_DIR = Path(__file__).resolve().parents[1]
STAGED_DIR = BASE_DIR / "data" / "staged"
IMAGE_DIR = BASE_DIR / "images"
IMAGE_DIR.mkdir(parents=True, exist_ok=True)  
def download_image(url: str, filename: str) -> str:
    """Downloads image from URL and saves to /data/images. Returns local path."""
    try:
        resp = requests.get(url, timeout=20)
        if resp.status_code == 200:
            img_path = IMAGE_DIR / filename
            with open(img_path, "wb") as f:
                f.write(resp.content)
            return str(img_path)
        else:
            print(f"Failed to download image → {url}")
            return None
    except Exception as e:
        print(f"Error downloading {url}: {e}")
        return None
def get_latest_nasa_csv():
    csv_files = list(STAGED_DIR.glob("nasa_cleaned_*.csv"))
    if not csv_files:
        raise FileNotFoundError(f"No staged NASA CSV files found in {STAGED_DIR}")
    latest = max(csv_files, key=lambda f: f.stat().st_mtime)
    print(f"Loading from CSV: {latest}")
    return latest
def load_to_supabase():
    csv_file = get_latest_nasa_csv()
    df = pd.read_csv(csv_file)
    df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")
    df["image_url"] = df.get("hdurl", df.get("url"))
    df = df.where(pd.notnull(df), None)
    local_paths = []
    for _, row in df.iterrows():
        url = row.get("image_url")
        if url and isinstance(url, str) and url.startswith("http"):
            filename = f"{row['title'].replace(' ', '_').replace('/', '_')}.jpg"

            path = download_image(url, filename)
            local_paths.append(path)
        else:
            local_paths.append(None)
    df["local_image_path"] = local_paths
    records = df[["date", "title", "explanation", "media_type", "image_url"]].to_dict("records")
    batch_size = 20
    total = len(records)
    for i in range(0, total, batch_size):
        batch = records[i:i+batch_size]
        response = supabase.table("nasa_apod").insert(batch).execute()
        if getattr(response, "error", None):
            print("Insert Error:", response.error)
            break
        print(f"Inserted rows {i+1} → {min(i+batch_size, total)}")
        time.sleep(0.3)

    print("\nDONE — NASA APOD data inserted & images stored locally")
    print(f"local images located in: {IMAGE_DIR}")
if __name__ == "__main__":
    load_to_supabase()
