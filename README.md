# DAMO_630_4 Group 2 - Dynamic Speed Limits on Highway 401

Prototype that recommends a speed limit per segment and time window on Highway 401 (Renforth Dr to Keele St, about 16 km), using real data from a corridor that already runs variable speed limits (WSDOT I-5, Seattle, 2011) and real Ontario data (MTO volumes, CVS hourly counts, 2019 truck speeds, Pearson weather).

> **For step-by-step Databricks setup, teammate workspace sharing, and local installation, see [`SETUP_GUIDE.md`](SETUP_GUIDE.md).**

**Status (Dec 6, 2026):** NB01-NB06 and NB99 run end to end in **both** modes (local VS Code and Databricks Serverless). All numbers in this README and in the notebooks' text come from the **official Databricks Serverless run**, where NB99 passes **62 of 62** independent checks (49 for NB01-NB04, 13 for NB05). A local run on the same library versions reproduces them except for the last decimals of NB04's model-dependent figures (for example 54.9% vs 55.1% of hours below 100 km/h) and the latency figures, which depend on the machine.

## How to run

### Step 0 - Download the data (local machine)
Databricks Free Edition restricts outbound internet, so data is downloaded locally (and uploaded for Databricks). Both scripts take `--out` and skip files already downloaded.

```bash
python download_i5.py      --out Data/_downloads/seattle_i5_2011   # 10 files, about 3.6 GB (only the files the notebooks use; --all = everything)
python download_ontario.py --out Data/_downloads/ontario_401       # 17 files, about 690 MB (no manual downloads needed any more)
```

| Script | Fetches |
| --- | --- |
| `download_i5.py` | USDOT "Seattle 20 Second Freeway" (5 detector zips, loop metadata, correction factors) and "Seattle Freeway Travel Times" (weather, incidents, `Seattle_VariableMessageSigns.zip`) |
| `download_ontario.py` | ECCC Pearson hourly weather 2019 (12 CSVs), ORSAR 2016, MTO volumes 1998-2010 (fallback), **MTO Traffic Volumes 1988-2024** (TechPubs link), **CVS hourly counts** (iCorridor / ArcGIS Hub CSV), **2019 truck speeds** (iCorridor / ArcGIS Hub GeoJSON, 614 MB) |

Then build the 11 files of the volume root (same layout locally and on Databricks):

```bash
mv Data/_downloads/seattle_i5_2011/{2011-*,CabinetsInfo_and_LoopsInfo,CorrectionFactors,Seattle_Weather,Seattle_Incidents}.zip Data/raw_data/
unzip -j Data/_downloads/seattle_i5_2011/Seattle_VariableMessageSigns.zip WSDOT_ATM.zip -d Data/raw_data/   # the inner ATM zip
python -c "import shutil; shutil.make_archive('Data/raw_data/ontario_401', 'zip', 'Data/_downloads', 'ontario_401')"
```

`Data/raw_data/` must then hold: `2011-05-01_to_2011-05-15.zip`, `2011-05-16_to_2011-05-30.zip`, `2011-05-31_to_2011-06-12.zip`, `2011-10-11_to_2011-10-25.zip`, `2011-10-26_to_2011-10-31.zip`, `WSDOT_ATM.zip`, `CabinetsInfo_and_LoopsInfo.zip`, `CorrectionFactors.zip`, `Seattle_Weather.zip`, `Seattle_Incidents.zip`, `ontario_401.zip`. `Data/` is git-ignored.

### Step 1a - Local fast-dev mode (VS Code, kernel `Python (ADA-Group2_A2)`)
- Python 3.12.3, PySpark 4.3.0, pandas 2.3.3, numpy 2.3.4, pyarrow 21.0.0, scipy 1.16.3, scikit-learn 1.7.2, joblib 1.5.2, matplotlib 3.10.6 (the same versions Databricks Serverless ships, so both platforms fit identical models; seaborn is not needed), Java 21 and, on Windows only, Hadoop `winutils.exe` + `hadoop.dll` (full install steps in `SETUP_GUIDE.md`, Section 4).
- Machine-specific settings come from OS environment variables: `JAVA_HOME`, `HADOOP_HOME` (Windows only) and optional `SPARK_DRIVER_MEMORY` (default `8g`; use `4g` on 8 GB laptops). Jorge's `J:\Environments` folders are used only as Windows fallbacks when the variable is unset and the folder exists.
- Each notebook's setup cell (A.2) detects the platform and sets `RAW_DIR = Data/raw_data`, table names `group2_dynamic_speed_limits_hwy401.<table>` and storage as **Parquet** under `Data/spark-warehouse/` (no `delta-spark` release supports PySpark 4.3 yet), plus a local `display()`.
- Run in order: NB01 (about 11 min) -> NB02 (about 3 min) -> NB03 (about 3 min) -> NB04 (about 3 min) -> NB05 (about 4 min) -> NB99 (about 2 min).

### Step 1b - Databricks Serverless mode
- Catalog `workspace`, schema `group2_dynamic_speed_limits_hwy401`, volume `raw_data`; upload the 11 files above (3.46 GB in total) to the volume root (as zips, not extracted).
- The same notebooks detect Databricks and use `/Volumes/workspace/group2_dynamic_speed_limits_hwy401/raw_data`, three-part table names and **Delta** tables (ACID writes). `zipfile-deflate64` is installed only if `unzip` is missing.

### Step 2 - Notebooks

| Notebook | Course module | Output tables | Local runtime |
| --- | --- | --- | --- |
| `NB01_ingest_aggregate.ipynb` | Module 1 (4 Vs), Module 2 (ingestion, storage) | `loop_5min` | about 11 min |
| `NB02_corridor_table.ipynb` | Module 1 (Variety, Velocity, Veracity), Module 2 | `corridor_5min` | about 3 min |
| `NB03_features_synthetic.ipynb` | **Module 4 - Synthetic Data Generation** (Pillars 1 and 3) | `i5_features`, `i5_synthetic_rain`, `i5_synthetic_config`, `hwy401_hourly_synth`, `hwy401_atri_links`, `hwy401_atri_hourly` | about 3 min |
| `NB04_forecast_rules.ipynb` | Module 2 (ML analytics, visualization), Module 4 (Pillar 2 - TSTR), Module 5 bridge | `i5_test_predictions`, `i5_benchmark`, `i5_condition_effects`, `hwy401_recommended`; model `raw_data/models/i5_speed_model.joblib` | about 3 min |
| `NB05_stream_replay.ipynb` | **Module 5 - Mining Data Streams** (stream model, HyperLogLog, decaying windows, reservoir sampling), Spark Structured Streaming | `i5_stream_decisions`, `i5_stream_metrics`, `i5_stream_hll`; replay files `raw_data/_stream_in/october_replay/`, checkpoints `raw_data/_stream_chk/i5_replay/` | about 4 min |
| `NB06_dashboard` | Business-oriented visualisation | none - queries behind the AI/BI dashboard; dashboard file `NB06_dashboard.lvdash.json` | under a minute |
| `NB99_verification.ipynb` | Quality assurance | none - 62 independent PASS / CHECK checks (NB01-NB05) | about 2 min |

All notebooks are rerunnable; NB01 skips days already processed; NB05 resets its replay files, checkpoints and output tables before each replay.

### Step 3 - Dashboard
To recreate the AI/BI dashboard: Workspace > Import > `NB06_dashboard.lvdash.json`, then Publish. It reads the NB04 tables, so run NB01-NB04 first.

## Improvements in this version (approved changes L1-L5 and decision D14)

| ID | Change | Effect |
| --- | --- | --- |
| L1 | NB02 carries the **hourly** Boeing Field temperature and wind forward for at most 55 min on a complete 5-minute grid; **rain is never carried** (it is an accumulation) | Temperature coverage 9.5% -> 99.4% of windows; copula input 213 -> **2,292** real rainy rows |
| L2 | NB03 uses two independent random streams (`rng_copula`, `rng_401`) from `RANDOM_STATE = 42` | Copula changes can no longer move the 401 volumes (checked in NB99) |
| L3 | NB04 uses one `recommend_401()` for the headline and every sensitivity scenario (caps and smoothing included) | Sensitivity baseline = headline (55.1%, asserted); the snow factor turns out to have no effect on the KPI |
| L4 | NB99: WSDOT 30 mph accepted as a documented operator override (count and share printed); expected values re-synced; new checks for L1-L3, L5, Pillar 3 | 49 of 49 PASS for NB01-NB04 (62 of 62 with the 13 NB05 checks) |
| L5 | `SEED` -> `RANDOM_STATE = 42`; missing-truck-speed fallback; pandas `groupby().apply` FutureWarnings fixed; ANSI-safe `try_cast` / `try_to_timestamp` everywhere | Identical behaviour on local Spark 4.3 (ANSI on) and Databricks |
| D14 | Temperature removed from the **forecast** features (kept in the data and the copula) | With complete temperature the model learned a May-June season proxy (overall MAE 1.79 vs 1.72); without it the model ties persistence and wins on congestion |

Also: dual-mode setup cell in every notebook; exact assignment header; style-guide structure (design-decision registers, concept-first blocks, interpretation and Part summaries); new charts (completeness, direction check, correlation heatmaps, KS, truck-speed profile, ADT vs AADT, MAE by condition, WSDOT agreement, 401 limit distribution, sensitivity heatmap); `download_ontario.py` now fetches the three formerly manual files and NB03 reads both the browser and the ArcGIS Hub encodings of the truck-speed GeoJSON.

## Data scope
- **I-5 (learning and validation):** May 1 - Jun 12, 2011 (train) and Oct 11-31, 2011 (test), the rainiest months in the six-month dataset. Corridor = 15 WSDOT sign gantries, I-5 northbound, milepost 157.2-164.5 (about 11.7 km).
- **Highway 401 (application):** 7 MTO segments, LHRS 47672 (Renforth Dr, IC 349) to 47656 (Keele St, IC 362), 15.8 km, year 2019 (most recent pre-COVID year).

## Results (official Databricks Serverless run, Dec 2026; verified by NB99, 62 of 62 PASS)
| Step | Result |
| --- | --- |
| NB01 | 66 days (May 1 - Jun 14, Oct 11-31), 3,015 detectors, **53,272,089** 5-minute records from **777.2 million** valid 20-second readings; 97.3% valid within kept records; every day 96.7-97.6% complete |
| NB02 | 257,970 gantry-windows (train 173,895 / test 84,075); real WSDOT speed in every row; WSDOT posted a reduced limit in 21.5-23.3% of windows; rain in 1.6-1.8%; incidents active in 4.4-4.7% |
| NB02 direction check | Signs control **northbound**: speed-occupancy correlation -0.79 (N) vs -0.36 (S) |
| NB02 station matching | Gantry-station gap 0.15-0.16 mi; detector inputs within 0.5 mi for 75-80% of windows (3 central gantries never matched) |
| NB02 hourly weather (L1) | Temperature present in 99.4% of windows (9.5% before) |
| NB03 synthetic rain (Gaussian copula) | **2,292** real rainy training rows (213 before L1) -> 4,584 synthetic; KS <= 0.012 per column; mean correlation gap 0.091 (strongest dependencies attenuated, e.g. occupancy-speed -0.86 -> -0.54); 0 test rows, 0 exact copies, 0.1% near-copies |
| NB03 synthetic 401 traffic | 2019 hourly volumes for 7 segments x 2 directions (122,640 rows); annual mean within **-0.7% to +0.6%** of MTO AADT for every segment |
| NB03 real 401 truck speeds | Eastbound weekday low of **27 km/h at 5 pm** (free flow 88-92 km/h); 7 lanes per direction (express + collector) |
| NB03 Pearson 2019 weather | Wet 16.6% of hours, snow 7.8%, fog 5.8% (vs about 1.7% wet windows in the Seattle sample) |
| NB04 forecast (Oct test, 83,385 windows) | MAE "next = now" 1.72 mph, final model 1.72 overall; congested 6.71 vs 7.02 (4.5% lower); **breakdowns 17.97 vs 25.99 (30.9% lower)**; wet windows: persistence 1.36 vs 1.52 |
| NB04 synthetic usefulness (Pillar 2) | **TSTR** (4,584 synthetic rows) 2.39 vs **TRTR** on the 2,292 source rows 2.40 (ratio 0.99) and on all 3,060 real rainy rows 1.99; adding synthetic rows makes the wet-window error slightly worse (+1.8%, 1.49 -> 1.51), so the production model is real-data-only |
| NB04 benchmark vs WSDOT (limit posted 15 min later, 73,419 windows) | **83.0% exact, 93.7% within 5 mph, 97.5% within 10 mph**; reduction precision 85.5%, recall 89.4%, F1 87.4%; 43.7% of 2,063 WSDOT reduction onsets already flagged |
| NB04 fixed-limit case | Fixed 60 mph: real speed 15+ mph below it in 13.3% of windows |
| NB04 condition effects (real I-5) | Incident: speed 6.4% below normal, congestion 29.3% vs 11.2% (2.6x); blocking incident: 7.6% below normal; off-peak rain: no measurable effect (no peak-hour rain in sample) |
| NB04 401 recommendation (2019) | **55.1%** of segment-hours below 100 km/h, 26.9% above (110); **71.5% of vehicles** under a reduced limit; expected speed 30+ km/h below the fixed 100 in 24.2% of hours; weather drives 16.7% of hours |
| NB04 401 bottlenecks (real truck speeds) | EB PM peak 22-33 km/h on all segments; EB AM worst at Renforth / Hwy 427 (26-31 km/h, 7-8 am); WB west end rarely below about 70 km/h |
| NB04 sensitivity | Hours below 100 km/h: 48.1-73.0% across free-flow assumption 120-100 km/h (dominant); 55.1-59.4% across wet factor 1.00-0.90; snow factor no effect (snow hours capped at 90 km/h) |
| NB05 stream replay (Oct 11-31 as 21 daily micro-batches) | **84,075** decisions (one per arriving window, incl. 690 without a 15-minute target) in one pass; `trigger(availableNow=True)` + `foreachBatch`; engine state never above **195** values (13 timestamps x 15 gantries) |
| NB05 stream-vs-batch parity | **100%** identical features, forecasts and limits on the 83,385 shared windows; streamed WSDOT benchmark = NB04 (83.0% / 93.7% / 43.7% early onsets) |
| NB05 timeliness and stability | Tick latency p50 / p95 / p99 159.2 / 264.4 / 315.4 ms (max 490.7 ms) on Databricks Serverless vs a 300,000 ms (5-minute) budget: 951x headroom, 0 ticks over; throughput 84 windows/s scoring, 73 windows/s end to end; sign changes 1.13 per gantry-hour vs WSDOT 0.83, but only 23.8% larger than 5 mph (WSDOT 51.0%) |
| NB05 Module 5 techniques | HyperLogLog: 0.48% mean daily error with 13 KB (rsd 0.01), 4.65% with 416 B, vs 2.2 MB and growing for exact counting; decaying window lambda = 0.3 confirmed a breakdown in 15 min without the false recovery of a 15-min rolling mean; reservoir k = 500 representative (all KS p > 0.2) |
| NB05 401 dry run (Tue Jan 29, 2019, snow) | Hour-by-hour `recommend_401()` = NB04 for all 336 segment-hours; 0 smoothing violations; snow and visibility rules active; a non-snow hour jumps to 110 km/h (needs a weather hold time) |
| NB06 dashboard | Page 1 (Highway 401): **55.1%** of segment-hours below 100 km/h, **71.5%** of vehicles under a reduced limit, **26.9%** of hours at 110 km/h; eastbound at 80 km/h for most of the weekday. Page 2 (I-5 validation): **83.0%** exact match, **93.7%** within 5 mph, **89.4%** of WSDOT slowdowns caught; breakdown error **30.9% lower** than "next = now" (17.97 vs 25.99 mph) |

## Assumptions and data notes (for the report)
- WSDOT `LocalSpeed` is concentrated at 65 mph (free-flow median 65 at all 15 gantries; rare values up to 70), so the I-5 data mainly describes speed **reductions**, not speeds above 65 mph.
- WSDOT occasionally posted 30 mph, below the 35 mph minimum in its sign settings (likely operator overrides: 186 of 206,855 posted windows, 0.09%); our rules use 35 as the minimum, which slightly understates agreement.
- Boeing Field weather is hourly (about :53 past the hour). Temperature and wind are carried forward up to 55 min (L1); rain is used only where reported and summed over the last hour.
- Temperature is not a forecast feature (D14): it acted as a season proxy between May-June training and October testing.
- Off-peak rain had no measurable effect; the sample has no weekday-peak rain, so the peak rain effect could not be estimated. The 401 uses the measured factor (1.0) with a sensitivity range (0.95, 0.90).
- 401 free-flow 85th-percentile car speed = 110 km/h with the speed ratio capped at 1.0, so the highest recommended limit is **110 km/h** (the brief allows 120); snow factor 0.85, caps of 90 km/h in snow and 80 km/h below 1 km visibility (stated assumptions, see sensitivity).
- Regular I-5 limit when a sign is blank = 60 mph (metadata: at-rest signs usually show 60 mph).
- A detector missing from a month's correction-factor file keeps its latest earlier assessment; detectors WSDOT flagged as faulty are excluded.
- The detector zips use Deflate64, which Python's built-in zip reader can't open; notebooks extract with the system `unzip` tool (fallback: `zipfile-deflate64`).
- The zip named `2011-05-31_to_2011-06-12` actually contains data to Jun 14, so NB01 processed 66 days; the corridor analysis (NB02 onward) uses the planned 64 days.
- Synthetic random variation is log-normal with mean exactly 1 (an earlier version averaged +1.3% and biased volumes upward; fixed).
- 401 hourly shape = average of the nearest CVS sites with counts (Trafalgar, Whitby); the GTA sites (Downsview, Kennedy) report zeros.
- 401 daily traffic split 50/50 by direction; seasonal factors from MTO SAWDT and WADT.
- Local runs use Parquet instead of Delta (no `delta-spark` build for PySpark 4.3); rows written are identical.
- NB05 replays historical files from a Volume (no Kafka broker on Free Edition); its signs change more often than WSDOT's (in smaller steps) because no hysteresis / minimum hold-time rule exists yet - the main change recommended before a pilot.

## Sources and licences
- USDOT ITS JPO, "Seattle 20 Second Freeway" and "Seattle Freeway Travel Times" (WSDOT / University of Washington TRAC), CC BY-SA 3.0.
- Ontario Ministry of Transportation: Traffic Volumes 1988-2024; Commercial Vehicle Survey hourly counts; Average truck travel speed and performance indices 2019; ORSAR 2016. Open Government Licence - Ontario.
- Environment and Climate Change Canada, Historical Climate Data, Toronto Intl A (station 51459), hourly, 2019.
