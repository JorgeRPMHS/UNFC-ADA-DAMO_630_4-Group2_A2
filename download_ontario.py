"""Download the Ontario / Highway 401 files that can be fetched by URL.

Run locally (Databricks Free Edition restricts outbound internet), then upload the
contents of `ontario_401/` to the Databricks Volume.

Fetched here:
  - ECCC hourly weather, Toronto Pearson (TORONTO INTL A, station ID 51459), 2019, 12 monthly CSVs
  - ORSAR 2016 open-data ZIP (provincial collision summary tables)
  - Fallback: Ontario traffic volume 1998-2010 CSV (only if the MTO 1988-2024 CSV can't be downloaded)

Downloaded manually from their pages (no stable direct link):
  - MTO Traffic Volumes 1988-2024 CSV + metadata PDF
  - Truck travel speed 2019 (iCorridor) CSV
  - Commercial Vehicle Survey hourly traffic (iCorridor) CSV
"""
import os
import urllib.request

OUT = "ontario_401"
YEAR = 2019            # most recent pre-COVID year; matches the 2019 truck speed data
PEARSON_STATION_ID = 51459

os.makedirs(f"{OUT}/eccc_pearson_{YEAR}", exist_ok=True)


def fetch(url: str, path: str) -> None:
    if os.path.exists(path) and os.path.getsize(path) > 0:
        print("Already have", path)
        return
    print("Downloading", path)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req) as r, open(path, "wb") as f:
        f.write(r.read())


# 1. ECCC hourly weather (one CSV per month)
for month in range(1, 13):
    url = (
        "https://climate.weather.gc.ca/climate_data/bulk_data_e.html"
        f"?format=csv&stationID={PEARSON_STATION_ID}&Year={YEAR}&Month={month}"
        "&Day=1&timeframe=1&submit=Download+Data"
    )
    fetch(url, f"{OUT}/eccc_pearson_{YEAR}/pearson_hourly_{YEAR}_{month:02d}.csv")

# 2. ORSAR 2016 open data (summary tables)
fetch(
    "https://data.ontario.ca/dataset/ca1046dc-dc69-4467-8113-8871c5ea7254/resource/"
    "ecd5aadc-b110-4306-8b07-de5e9c76f172/download/orsar2016-open_data.zip",
    f"{OUT}/orsar2016-open_data.zip",
)

# 3. Fallback traffic volumes (1998-2010); the MTO 1988-2024 CSV is preferred
fetch(
    "https://files.ontario.ca/opendata/1371_traffic_volumes.csv",
    f"{OUT}/traffic_volumes_1998_2010.csv",
)

print("Done. Now add the three manual downloads to the same folder.")
