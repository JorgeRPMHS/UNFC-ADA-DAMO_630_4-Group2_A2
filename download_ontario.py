"""Download the Ontario / Highway 401 files that can be fetched by URL.

Run locally (Databricks Free Edition restricts outbound internet), then upload the
contents of `ontario_401/` to the Databricks Volume.

Fetched here:
  - ECCC hourly weather, Toronto Pearson (TORONTO INTL A, station ID 51459), 2019, 12 monthly CSVs
  - ORSAR 2016 open-data ZIP (provincial collision summary tables)
  - Fallback: Ontario traffic volume 1998-2010 CSV (only if the MTO 1988-2024 CSV can't be downloaded)

  - MTO Traffic Volumes 1988-2024 CSV (MTO TechPubs portal resource link)
  - Commercial Vehicle Survey hourly traffic (iCorridor, ArcGIS Hub CSV export)
  - 2019 truck travel speed and performance indices (iCorridor, ArcGIS Hub GeoJSON export, ~614 MB)

If an MTO / ArcGIS link changes, download the same files by hand from:
  - https://www.library.mto.gov.on.ca/SydneyPLUS/TechPubs/Portal/tp/tvSplash.aspx
  - https://icorridor-mto-on-ca.hub.arcgis.com/datasets/7882c0fdd4c54ca78ace56e0d7c7ea44_0/about  (Download - CSV)
  - https://icorridor-mto-on-ca.hub.arcgis.com/datasets/71111ea2631c415492f5acd32fa6964d_0/about  (Download - GeoJSON)
NB03 finds them by pattern: Traffic_Volumes_1988-2024.csv, CVS_Traffic_Count*.csv, *.geojson.
"""
import argparse
import os
import shutil
import urllib.request

parser = argparse.ArgumentParser()
parser.add_argument("--out", default="ontario_401", help="output folder (default: ontario_401)")
OUT = parser.parse_args().out
YEAR = 2019            # most recent pre-COVID year; matches the 2019 truck speed data
PEARSON_STATION_ID = 51459

os.makedirs(f"{OUT}/eccc_pearson_{YEAR}", exist_ok=True)


def fetch(url: str, path: str) -> None:
    if os.path.exists(path) and os.path.getsize(path) > 0:
        print("Already have", path)
        return
    print("Downloading", path, flush=True)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    tmp = path + ".part"                      # never leave a truncated file under the final name
    with urllib.request.urlopen(req) as r, open(tmp, "wb") as f:
        shutil.copyfileobj(r, f, length=1 << 20)   # stream (the GeoJSON is ~614 MB)
    os.replace(tmp, path)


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

# 4. MTO Traffic Volumes 1988-2024 (used by NB03 for 2019 AADT / SAWDT / WADT)
fetch(
    "https://www.library.mto.gov.on.ca/SydneyPLUS/TechPubs/Theme.aspx"
    "?r=702797&f=files%2fTraffic_Volumes_1988-2024.csv&m=resource",
    f"{OUT}/Traffic_Volumes_1988-2024.csv",
)

# 5. iCorridor (ArcGIS Hub) exports: CVS hourly counts (CSV) and 2019 truck speeds (GeoJSON)
HUB = "https://hub.arcgis.com/api/v3/datasets/{}_0/downloads/data?format={}&spatialRefId=4326&where=1%3D1"
fetch(HUB.format("7882c0fdd4c54ca78ace56e0d7c7ea44", "csv"),
      f"{OUT}/CVS_Traffic_Count_(weekday_weekend_combined)_hub.csv")
fetch(HUB.format("71111ea2631c415492f5acd32fa6964d", "geojson"),
      f"{OUT}/atri2019_speedindices_hub.geojson")

print("Done:", OUT)
