import requests
import pandas as pd
import time
import os

token = os.getenv("ROOT_API_TOKEN")

if not token:
    raise ValueError("API token not found")

headers = {"authorization": f"Token {token}"}
url = "https://rootleague.pliskin.dev/api/match/"

matches = []

session = requests.Session()

rate_limited = False

try:
    while url:
        print("downloading", url)

        response = session.get(url,  headers=headers, params={"limit": 100}
                               if "?" not in url else None,
                               timeout=60)

        response.raise_for_status()
        data = response.json()
        matches.extend(data["results"])
        print("Downloaded:", len(matches))
        url = data["next"]
        if url:
            time.sleep(1)

except requests.exceptions.HTTPError as error:
    if error.response is None or error.response.status_code != 429:
        raise
    rate_limited = True
    print("Rate limited by the server; saving matches downloaded so far.")


match_df = pd.json_normalize(matches)

match_df.to_csv("matches.csv", index=False)

if rate_limited:
    print("Download stopped early because of the rate limit.")
else:
    print("Download complete")
print("total matches:", len(matches))