"""Download the USDOT / WSDOT Seattle I-5 (2011) files used by NB01-NB04.

Usage (from the repo root):
    python download_i5.py --out Data/raw_data/_downloads/seattle_i5_2011        # only the files the notebooks use
    python download_i5.py --out Data/raw_data/_downloads/seattle_i5_2011 --all  # every attachment (many GB)

Sources (data.transportation.gov, CC BY-SA 3.0):
  - ixg2-6cni  "Seattle 20 Second Freeway"     (loop detector zips, loop metadata, correction factors)
  - 9v5g-t8u8  "Seattle Freeway Travel Times"  (weather, incidents, ATM / variable message signs)
"""
import argparse
import json
import os
import urllib.parse
import urllib.request

DATASETS = ["ixg2-6cni", "9v5g-t8u8"]  # detectors; weather/incidents/signs
SKIP = ("Bus", "SoundTransit", "Sensys", "TimingPlans")  # not needed (used with --all)

# Files read by NB01-NB04 (train May 1 - Jun 12, test Oct 11 - Oct 31, 2011)
NEEDED = {
    "2011-05-01_to_2011-05-15.zip",
    "2011-05-16_to_2011-05-30.zip",
    "2011-05-31_to_2011-06-12.zip",
    "2011-10-11_to_2011-10-25.zip",
    "2011-10-26_to_2011-10-31.zip",
    "CabinetsInfo_and_LoopsInfo.zip",
    "CorrectionFactors.zip",
    "Seattle_Weather.zip",
    "Seattle_Incidents.zip",
    "Seattle_VariableMessageSigns.zip",  # contains WSDOT_ATM.zip (ATM sign displays)
}

parser = argparse.ArgumentParser()
parser.add_argument("--out", default="seattle_i5_2011", help="output folder")
parser.add_argument("--all", action="store_true", help="download every attachment, not only NEEDED")
args = parser.parse_args()
OUT = args.out
os.makedirs(OUT, exist_ok=True)

for ds in DATASETS:
    meta = json.load(urllib.request.urlopen(
        f"https://data.transportation.gov/api/views/{ds}"))
    for a in meta.get("metadata", {}).get("attachments", []):
        name = a.get("filename") or a.get("name")
        if args.all:
            if any(s in name for s in SKIP):
                continue
        elif name not in NEEDED:
            continue
        url = (f"https://data.transportation.gov/api/views/{ds}/files/"
               f"{a['assetId']}?download=true&filename={urllib.parse.quote(name)}")
        path = os.path.join(OUT, name)
        if os.path.exists(path) and os.path.getsize(path) > 0:
            print("Already have", name)
            continue
        print("Downloading", name, flush=True)
        tmp = path + ".part"                      # never leave a truncated file under the final name
        urllib.request.urlretrieve(url, tmp)
        os.replace(tmp, path)
print("Done:", OUT)
