
import requests
import json
from pathlib import Path

DATA_DIR = Path("data")
DATA_DIR.mkdir(parents=True, exist_ok=True)

BASE_URL = "https://raw.githubusercontent.com/hudl/open-data/master/data"

# Load downloaded matches
with open(DATA_DIR / "matches.json", "r", encoding="utf-8") as file:
    matches = json.load(file)

print("Total matches:", len(matches))

# Download event data for every match
for index, match in enumerate(matches, start=1):

    match_id = match["match_id"]

    url = f"{BASE_URL}/events/{match_id}.json"

    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()

        events = response.json()

        file_path = DATA_DIR / f"events_{match_id}.json"

        with open(file_path, "w", encoding="utf-8") as file:
            json.dump(events, file)

        print(f"{index}/{len(matches)} - Match {match_id} downloaded")

    except requests.RequestException as error:
        print(f"Error downloading match {match_id}: {error}")

print("\nEVENT DOWNLOAD COMPLETED!")
