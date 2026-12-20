import requests
import pandas as pd
import time
import os

token = os.getenv("ROOT_API_TOKEN")

if not token:
    raise ValueError("API token not found")

headers = {"authorization": f"Token {token}"}
url = "https://rootleague.pliskin.dev/api/match/"

# If matches.csv exists and is not empty, load it and check for the
# latest modified date. 
# Otherwise, initialize an empty DataFrame and set latest_modified to None.
csv_path = "matches.csv"
if os.path.exists(csv_path) and os.path.getsize(csv_path) > 0:
    cached_matches = pd.read_csv(csv_path)
    latest_modified = None
    if "date_modified" in cached_matches.columns:
        modified_dates = pd.to_datetime(
            cached_matches["date_modified"], utc=True, errors="coerce"
        )
        if modified_dates.notna().any():
            latest_modified = modified_dates.max()
else:
    cached_matches = pd.DataFrame()
    latest_modified = None

matches = []

session = requests.Session()
#setting params for the request, including limit and date_modified 
# if applicable
rate_limited = False
request_params = {"limit": 100}
if latest_modified is not None:
    request_params["date_modified__gte"] = latest_modified.isoformat()

# data is downloaded in a loop until there are no more pages or
# until the server rate limits the requests
try:
    while url:
        print("downloading", url)

        response = session.get(
            url, headers=headers, params=request_params, timeout=60
        )
        request_params = None

        response.raise_for_status()
        data = response.json()
        matches.extend(data["results"])
        print("Downloaded:", len(matches))
        url = data["next"]
        if url:
            time.sleep(1)
# If an error occurs
except requests.exceptions.HTTPError as error:
    if error.response is None or error.response.status_code != 429:
        raise
    rate_limited = True
    print("Rate limited by the server; the existing cache was not changed.")

if rate_limited:
    print("Download stopped early. Run the script again to retry.")
    
# Concatenate the new matches with the cached matches, remove duplicates,
# and save to CSV
else: 
    if matches:
        new_matches = pd.json_normalize(matches)
        all_matches = pd.concat(
            [cached_matches, new_matches], ignore_index=True, sort=False
        )
        all_matches = all_matches.drop_duplicates(subset="id", keep="last")
        all_matches.to_csv(csv_path, index=False)
        print("Download complete")
        print("New matches added:", len(new_matches))
        print("total matches in cache:", len(all_matches))
    else:
        print("No new or modified matches found.")
        print("total matches in cache:", len(cached_matches))