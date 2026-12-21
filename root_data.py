import ast
import requests
import pandas as pd
import time
import os

token = os.getenv("ROOT_API_TOKEN")

if not token:
    raise ValueError("API token not found")

headers = {"authorization": f"Token {token}"}
url = "https://rootleague.pliskin.dev/api/match/"

# Function to export matches and participants to CSV files for Power BI
def export_power_bi_tables(all_matches):
    match_table = all_matches.drop(columns=["participants"], errors="ignore")
    match_table = match_table.rename(columns={"id": "match_id"})
    if "match_id" not in match_table.columns:
        match_table.insert(0, "match_id", pd.Series(dtype="int64"))

    participant_rows = []
    for _, match in all_matches.iterrows():
        participants = match.get("participants", [])
        if isinstance(participants, str):
            participants = ast.literal_eval(participants)
        if participants is None or (
            pd.api.types.is_scalar(participants) and pd.isna(participants)
        ):
            participants = []
        if not isinstance(participants, list):
            raise TypeError("Match participants must be a list.")

        for participant in participants:
            if not isinstance(participant, dict):
                raise TypeError("Each match participant must be a dictionary.")
            participant_row = {"match_id": match["id"], **participant}
            if "id" in participant_row:
                participant_row["participant_id"] = participant_row.pop("id")
            participant_rows.append(participant_row)

    participant_table = pd.DataFrame(participant_rows)
    if "match_id" not in participant_table.columns:
        participant_table["match_id"] = pd.Series(dtype="int64")
    if "participant_id" not in participant_table.columns:
        participant_table["participant_id"] = pd.Series(dtype="int64")
    participant_table.to_csv("participants_powerbi.csv", index=False)
    match_table.to_csv("matches_powerbi.csv", index=False)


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
        all_matches = cached_matches
        print("No new or modified matches found.")
        print("total matches in cache:", len(cached_matches))
    export_power_bi_tables(all_matches)
    print("Power BI tables written: matches_powerbi.csv, participants_powerbi.csv")