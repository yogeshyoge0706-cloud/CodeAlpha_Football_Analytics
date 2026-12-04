
import requests
import json
from pathlib import Path

# Create the data folder
DATA_DIR = Path("data")

if DATA_DIR.exists() and not DATA_DIR.is_dir():
    raise RuntimeError(
        "'data' is a file, not a folder. "
        "Rename or remove that file, then run again."
    )

DATA_DIR.mkdir(parents=True, exist_ok=True)

BASE_URL = "https://raw.githubusercontent.com/hudl/open-data/master/data"


def download_json(url, filename):
    print(f"Downloading {filename}...")

    response = requests.get(url, timeout=30)
    response.raise_for_status()

    data = response.json()

    file_path = DATA_DIR / filename

    with open(file_path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)

    print(f"Successfully saved {filename}")

    return data


# Download competition details
competitions = download_json(
    f"{BASE_URL}/competitions.json",
    "competitions.json"
)

# Find Premier League 2015/2016
competition = next(
    (
        item for item in competitions
        if item["competition_name"] == "Premier League"
        and item["season_name"] == "2015/2016"
    ),
    None
)

if competition is None:
    raise ValueError("Premier League 2015/2016 not found!")

competition_id = competition["competition_id"]
season_id = competition["season_id"]

print("\nCompetition:", competition["competition_name"])
print("Season:", competition["season_name"])

# Download match data
matches_url = (
    f"{BASE_URL}/matches/{competition_id}/{season_id}.json"
)

matches = download_json(matches_url, "matches.json")

# Final summary
print("\n========== DOWNLOAD COMPLETE ==========")
print("Total matches:", len(matches))
print("Competition: Premier League")
print("Season: 2015/2016")
print("=======================================")
