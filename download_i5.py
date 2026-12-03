import json, os, urllib.request, urllib.parse

DATASETS = ["ixg2-6cni", "9v5g-t8u8"]  # detectors; weather/incidents/signs
SKIP = ("Bus", "SoundTransit", "Sensys", "TimingPlans")  # not needed
OUT = "seattle_i5_2011"
os.makedirs(OUT, exist_ok=True)

for ds in DATASETS:
    meta = json.load(urllib.request.urlopen(
        f"https://data.transportation.gov/api/views/{ds}"))
    for a in meta.get("metadata", {}).get("attachments", []):
        name = a.get("filename") or a.get("name")
        if any(s in name for s in SKIP):
            continue
        url = (f"https://data.transportation.gov/api/views/{ds}/files/"
               f"{a['assetId']}?download=true&filename={urllib.parse.quote(name)}")
        path = os.path.join(OUT, name)
        if not os.path.exists(path):
            print("Downloading", name)
            urllib.request.urlretrieve(url, path)
            