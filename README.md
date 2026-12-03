# DAMO630 Group 2 - Dynamic Speed Limits on Highway 401

## Repository contents
- `download_i5.py`, `download_ontario.py` - Step 0 data downloads (run locally)
- `NB01`-`NB04` - Databricks notebooks, run in order (exported with outputs)
- `NB99_verification` - independent checks of NB01-NB04 (29 checks)
- Notebooks import into Databricks via Workspace > Import > File.

Prototype that recommends a speed limit per segment and time window on Highway 401 (Renforth Dr to Keele St, about 16 km), using real data from a corridor that already runs variable speed limits (WSDOT I-5, Seattle, 2011) and real Ontario data (MTO volumes, truck speeds, Pearson weather).

**Status (Nov 27):** NB01-NB04 complete, run on Databricks and independently verified (NB99: 28 of 29 checks pass; the remaining one is a data note, see below). NB05 (stream replay) and NB06 (dashboard) in progress.

## How to run

### Step 0 - Download data (local machine)
Databricks Free Edition restricts outbound internet, so data is downloaded locally and uploaded.

| Script / source | Output |
| --- | --- |
| `download_i5.py` | `seattle_i5_2011/` - USDOT "Seattle 20 Second Freeway" + "Seattle Freeway Travel Times" files |
| `download_ontario.py` (or the `curl` loop if Python SSL fails on macOS) | `ontario_401/` - Pearson hourly weather 2019, ORSAR 2016, MTO volumes 1998-2010 |
| Manual: [MTO Traffic Volumes 1988-2024 CSV](https://www.library.mto.gov.on.ca/SydneyPLUS/TechPubs/Portal/tp/tvSplash.aspx) | `ontario_401/Traffic_Volumes_1988-2024.csv` |
| Manual: [CVS hourly traffic (iCorridor)](https://icorridor-mto-on-ca.hub.arcgis.com/datasets/7882c0fdd4c54ca78ace56e0d7c7ea44_0/about) - Download - CSV | `ontario_401/CVS_Traffic_Count_...csv` |
| Manual: [Truck travel speed 2019 (iCorridor)](https://icorridor-mto-on-ca.hub.arcgis.com/datasets/71111ea2631c415492f5acd32fa6964d_0/about) - Download - GeoJSON | `ontario_401/atri2019_speedindices_...geojson` |

Then: `zip -r ontario_401.zip ontario_401`

### Step 1 - Databricks setup
- Catalog `workspace`, schema `group2_dynamic_speed_limits_hwy401`, volume `raw_data`
- Upload these 11 files to the volume root (as zips, not extracted):
  - Detector data: `2011-05-01_to_2011-05-15.zip`, `2011-05-16_to_2011-05-30.zip`, `2011-05-31_to_2011-06-12.zip`, `2011-10-11_to_2011-10-25.zip`, `2011-10-26_to_2011-10-31.zip`
  - `WSDOT_ATM.zip` (the inner zip from `seattle_i5_2011/_atm/`, not `Seattle_VariableMessageSigns.zip`)
  - `CabinetsInfo_and_LoopsInfo.zip`, `CorrectionFactors.zip`, `Seattle_Weather.zip`, `Seattle_Incidents.zip`
  - `ontario_401.zip`

### Step 2 - Notebooks (run in order, Serverless compute)

| Notebook | Course module | Output tables (`workspace.group2_dynamic_speed_limits_hwy401.*`) | Runtime |
| --- | --- | --- | --- |
| `NB01_ingest_aggregate` | Mining Large-Scale Datasets | `loop_5min` | about 15-25 min |
| `NB02_corridor_table` | (data integration) | `corridor_5min` | a few min |
| `NB03_features_synthetic` | Synthetic Data Generation | `i5_features`, `i5_synthetic_rain`, `hwy401_hourly_synth`, `hwy401_atri_links`, `hwy401_atri_hourly` | a few min |
| `NB04_forecast_rules` | (application) | `i5_test_predictions`, `i5_benchmark`, `i5_condition_effects`, `hwy401_recommended`; model file `raw_data/models/i5_speed_model.joblib` | a few min |
| `NB99_verification` | (quality assurance) | none - prints PASS / CHECK for 29 independent checks | a few min |

All notebooks are rerunnable. NB01 skips days already processed.

## Data scope
- **I-5 (learning and validation):** May 1 - Jun 12, 2011 (train) and Oct 11-31, 2011 (test), the rainiest months in the six-month dataset. Corridor = 15 WSDOT sign gantries, I-5 northbound, milepost 157.2-164.5 (about 11.7 km).
- **Highway 401 (application):** 7 MTO segments, LHRS 47672 (Renforth Dr, IC 349) to 47656 (Keele St, IC 362), 16.0 km, year 2019 (most recent pre-COVID year).

## Results so far
| Step | Result |
| --- | --- |
| NB01 | 66 days (May 1 - Jun 14, Oct 11-31), 3,015 detectors, **53,272,089** 5-minute records from **777.2 million** valid 20-second readings; 97.3% valid within kept records |
| NB02 | 258,000 gantry-windows (train 173,895 / test 84,075); real WSDOT speed in every row; WSDOT posted a reduced limit in 21-23% of windows; rain in 1.6-1.8%; incidents active in 4-5% |
| NB02 direction check | Signs control **northbound**: speed-occupancy correlation -0.79 (N) vs -0.36 (S) |
| NB02 station matching | Gantry-station gap 0.15-0.16 mi; detector inputs matched within 0.5 mi for 75-80% of windows |
| NB03 synthetic rain (Gaussian copula) | 213 real rainy training rows -> 426 synthetic; KS statistic 0.016-0.049 per column; mean correlation gap 0.099 |
| NB03 synthetic 401 traffic | 2019 hourly volumes for 7 segments x 2 directions (122,640 rows); annual mean within **-1.6% to +0.7%** of MTO AADT for every segment |
| NB03 real 401 truck speeds | Eastbound weekday low of **27 km/h at 5 pm** (free flow about 88-96 km/h); 7 lanes per direction (express + collector) |
| NB03 Pearson 2019 weather | Wet 16.6% of hours, snow 7.8%, fog 5.8% (vs about 1.7% wet windows in the Seattle sample) |
| NB04 forecast (Oct test, 83,385 windows) | Mean absolute error: "next = now" 1.72 mph, final model 1.72 overall; congested 6.77 vs 7.02; **breakdowns 17.86 vs 25.99 (31% lower)** |
| NB04 synthetic usefulness | Wet test windows: base 1.50 -> base + synthetic 1.45 (small; not consistent across random draws). Train on 426 synthetic rows: 2.21 vs 1.91 on the 213 real rows they came from |
| NB04 benchmark vs WSDOT (limit posted 15 min later, 73,419 windows) | **82.9% exact, 93.6% within 5 mph, 97.4% within 10 mph**; reduction precision 85.7%, recall 89.1%, F1 87.4%; 43.4% of 2,063 WSDOT reduction onsets already flagged |
| NB04 fixed-limit case | Fixed 60 mph: real speed 15+ mph below it in 13.3% of windows |
| NB04 condition effects (real I-5) | Incident: speed 6.4% below normal, congestion 29.3% vs 11.2% (2.6x); blocking incident: 7.6% below normal; off-peak rain: no measurable effect (no peak-hour rain in sample) |
| NB04 401 recommendation (2019) | 55.1% of segment-hours below 100 km/h, 26.9% above (110); **71.5% of vehicles** under a reduced limit; expected speed 30+ km/h below the fixed 100 in 24.2% of hours |
| NB04 401 bottlenecks (real truck speeds) | EB PM peak 22-31 km/h on all segments; EB AM worst at Renforth / Hwy 427 (26-31 km/h, 7-8 am); WB west end rarely congested |
| NB04 sensitivity | Hours below 100 km/h: 46-73% across free-flow assumption 100-120 km/h (dominant); 55.0-59.3% across wet factor 1.00-0.90; snow factor minor |

## Assumptions and data notes (for the report)
- WSDOT `LocalSpeed` is concentrated at 65 mph (free-flow median 65 at all 15 gantries; rare values up to 70), so the I-5 data mainly describes speed **reductions**, not speeds above 65 mph.
- WSDOT occasionally posted 30 mph, below the 35 mph minimum in its sign settings (likely operator overrides); our rules use 35 as the minimum, which slightly understates agreement.
- Off-peak rain had no measurable effect; the sample has no weekday-peak rain, so the peak rain effect could not be estimated. The 401 uses the measured factor (1.0) with a sensitivity range (0.95, 0.90).
- 401 free-flow 85th-percentile car speed = 110 km/h, snow factor 0.85, caps of 90 km/h in snow and 80 km/h below 1 km visibility (stated assumptions, see sensitivity).
- Regular I-5 limit when a sign is blank = 60 mph (metadata: at-rest signs usually show 60 mph).
- A detector missing from a month's correction-factor file keeps its latest earlier assessment; detectors WSDOT flagged as faulty are excluded.
- The detector zips use a compression method Python's built-in zip reader can't open; notebooks extract with the system `unzip` tool (fallback: `zipfile-deflate64`).
- The zip named `2011-05-31_to_2011-06-12` actually contains data to Jun 14, so NB01 processed 66 days; the corridor analysis (NB02 onward) uses the planned 64 days.
- Synthetic random variation is log-normal with mean exactly 1 (an earlier version averaged +1.3% and biased volumes upward; fixed).
- 401 hourly shape = average of the nearest CVS sites with counts (Trafalgar, Whitby); the GTA sites (Downsview, Kennedy) report zeros.
- 401 daily traffic split 50/50 by direction; seasonal factors from MTO SAWDT and WADT.

## Sources and licences
- USDOT ITS JPO, "Seattle 20 Second Freeway" and "Seattle Freeway Travel Times" (WSDOT / University of Washington TRAC), CC BY-SA 3.0.
- Ontario Ministry of Transportation: Traffic Volumes 1988-2024; Commercial Vehicle Survey hourly counts; Average truck travel speed and performance indices 2019; ORSAR 2016. Open Government Licence - Ontario.
- Environment and Climate Change Canada, Historical Climate Data, Toronto Intl A (station 51459), hourly, 2019.
