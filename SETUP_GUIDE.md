# Setup Guide - Dynamic Speed Limits on Highway 401 (DAMO_630_4, Group 2)

For Jorge, Su Myat, Shun Lei and Gustavo. This guide gets the six notebooks (`NB01` -> `NB02` -> `NB03` -> `NB04` -> `NB05` -> `NB99`) running on **Databricks Free Edition** and/or on your own laptop in **VS Code**. The notebooks are identical in both places: the first setup cell (A.2) detects where it is running and picks the right paths, table names and storage format by itself.

Repository: `https://github.com/JorgeRPMHS/UNFC-ADA-DAMO_630_4-Group2_A2` (private - Jorge must add you as a collaborator, see 3.1).

---

## 1. Choosing your mode

| | **Databricks Free Edition** (recommended for teammates; required for final grading) | **Local VS Code** (`Python (ADA-Group2_A2)`) |
|---|---|---|
| What you install | Nothing - a browser is enough | Git, Python 3.12.3, Java 21, (Windows) Hadoop `winutils` |
| Compute | Serverless (no cluster to configure) | Your laptop (`local[*]` Spark) |
| Storage | Real **Delta tables** in Unity Catalog (`workspace.group2_dynamic_speed_limits_hwy401.*`) | Parquet folders in `Data/spark-warehouse/` |
| Data | Uploaded **once** (11 zips, 3.46 GB) and shared by the whole group | Each person downloads it (about 3.5 GB of zips; keep 10 GB free disk) |
| Full run time | about 35-45 min (NB01 is the longest) | about 30 min on a recent laptop (NB01 about 11 min, NB05 about 4 min) |
| Best for | Running and sharing the official pipeline, NB05 / NB06 work, grading | Fast offline iteration, debugging, reviewing charts |
| RAM | Not your concern | 16 GB recommended; 8 GB works with `SPARK_DRIVER_MEMORY=4g` |

---

## 2. Databricks Free Edition setup (workspace owner: Jorge)

### 2.1 Sign in
1. Go to `https://www.databricks.com/learn/free-edition` and click **Sign up** (or **Log in** if you already have an account). Sign-in works with an email one-time code, Google or Microsoft.
2. Free Edition gives you **one workspace** with **Serverless** compute only, which is all this project needs.

### 2.2 Create the schema and the volume (10 seconds)
The notebooks expect exactly: catalog `workspace` (already exists in Free Edition), schema `group2_dynamic_speed_limits_hwy401`, managed volume `raw_data`.

1. Left sidebar -> **SQL Editor** (or open any notebook and create a SQL cell).
2. Paste and run:

```sql
CREATE SCHEMA IF NOT EXISTS workspace.group2_dynamic_speed_limits_hwy401;
CREATE VOLUME IF NOT EXISTS workspace.group2_dynamic_speed_limits_hwy401.raw_data;
```

3. Check: **Catalog** (left sidebar) -> `workspace` -> `group2_dynamic_speed_limits_hwy401` -> `raw_data`. Its path is:
   `/Volumes/workspace/group2_dynamic_speed_limits_hwy401/raw_data`

### 2.3 Upload the 11 raw zip files
Upload these files from your local `Data/raw_data/` folder to the **root** of the volume (no sub-folder). Upload them **as `.zip` files - do not extract them**; the notebooks extract what they need.

| # | File | Size |
|---:|---|---:|
| 1 | `2011-05-01_to_2011-05-15.zip` | 767 MB |
| 2 | `2011-05-16_to_2011-05-30.zip` | 768 MB |
| 3 | `2011-05-31_to_2011-06-12.zip` | 771 MB |
| 4 | `2011-10-11_to_2011-10-25.zip` | 776 MB |
| 5 | `2011-10-26_to_2011-10-31.zip` | 310 MB |
| 6 | `WSDOT_ATM.zip` | 79 MB |
| 7 | `CabinetsInfo_and_LoopsInfo.zip` | 29 KB |
| 8 | `CorrectionFactors.zip` | 29 KB |
| 9 | `Seattle_Weather.zip` | 3 MB |
| 10 | `Seattle_Incidents.zip` | 0.3 MB |
| 11 | `ontario_401.zip` | 70 MB |
| | **Total** | **3.46 GB** |

> **Important:** upload `WSDOT_ATM.zip` (the ATM sign data **inside** `Seattle_VariableMessageSigns.zip`), **not** `Seattle_VariableMessageSigns.zip` itself. Your local `Data/raw_data/` already contains the right one. Do **not** upload the sub-folders of `Data/raw_data/` (`extracted/`, `models/`, `_tmp/`) - Databricks recreates them.

**Option 1 - browser (simplest).** Catalog -> `workspace` -> `group2_dynamic_speed_limits_hwy401` -> `raw_data` -> **Upload to this volume** -> drag the 11 files. Each file is well under the 5 GB browser limit; the five detector zips take a few minutes each.

**Option 2 - Databricks CLI (faster / resumable for the large zips).** Install the CLI (`winget install Databricks.DatabricksCLI` on Windows, `brew install databricks` on macOS), then:

```bash
databricks auth login --host https://<your-workspace>.cloud.databricks.com
for f in Data/raw_data/*.zip; do
  databricks fs cp "$f" dbfs:/Volumes/workspace/group2_dynamic_speed_limits_hwy401/raw_data/ --overwrite
done
```

(Volume paths in the CLI must start with `dbfs:/`. The loop copies only the zips, never the local sub-folders.)

### 2.4 Connect GitHub with a Databricks Git folder
1. **Create a GitHub token.** GitHub -> your avatar -> **Settings** -> **Developer settings** -> **Personal access tokens**:
   - **Jorge (repository owner):** *Fine-grained* token: Resource owner = `JorgeRPMHS`; Repository access = only `UNFC-ADA-DAMO_630_4-Group2_A2`; Permissions -> **Contents: Read and write**. A *Classic* token with scope **`repo`** also works.
   - **Teammates (collaborators): use a Classic token.** **Tokens (classic)** -> **Generate new token (classic)** -> Note `Databricks DAMO630` -> Expiration after Dec 6 -> tick scope **`repo`** only -> **Generate token**.
   Copy the token (you will not see it again).

   > **Why teammates cannot use a fine-grained token:** a fine-grained token only reaches repositories owned by its *Resource owner*, which can only be **you or an organization you belong to**. This repository belongs to Jorge's personal account, so it never appears in a collaborator's fine-grained token list, even after the invitation is accepted. A classic token with `repo` covers every repository you can access, including those where you are a collaborator. *Still failing?* Check that `https://github.com/JorgeRPMHS/UNFC-ADA-DAMO_630_4-Group2_A2` opens while you are logged in (a 404 means the invitation was not accepted on that GitHub account), and that Jorge sees you under **Settings -> Collaborators** rather than "Pending invite".
2. **Link it in Databricks.** Your avatar (top right) -> **Settings** -> **Linked accounts** -> **Git integration** -> provider **GitHub** -> **Personal access token** -> enter your GitHub username and paste the token -> **Save**.
3. **Clone the repo.** Left sidebar -> **Workspace** -> **Users** -> your email folder -> **Create** -> **Git folder** -> URL `https://github.com/JorgeRPMHS/UNFC-ADA-DAMO_630_4-Group2_A2.git` -> **Create Git folder**. It appears as `/Workspace/Users/<your-email>/UNFC-ADA-DAMO_630_4-Group2_A2`.

> *Fallback:* if Git folders are unavailable, or you only want a quick test, use **Workspace** -> your folder -> **Import** and upload the six `.ipynb` files directly. Changes made this way are not tracked in GitHub.

### 2.5 Attach Serverless and run the notebooks in order
1. Open `NB01_ingest_aggregate.ipynb` in the Git folder -> **Connect** (top right) -> **Serverless** -> **Run all**.
2. When it finishes, run `NB02` -> `NB03` -> `NB04` -> `NB05` -> `NB99` the same way, **in this order** (each one reads the tables the previous one wrote).

**What is normal on Databricks Serverless (not an error):**

| Where | What you will see | Why |
|---|---|---|
| Cell A.1 | `pyspark ... OK (Databricks build)` | Serverless runs a Databricks Connect build of Spark 4.3.0 (`4.3.0.dev0+databricks.connect...`); same Spark version. Every other line should say `OK`; a `MISMATCH` means Databricks updated its environment, so tell Jorge |
| Cell A.2 | `Platform  Databricks Serverless`, `Table format  delta`, a `/Volumes/...` `RAW_DIR` and three-part table names | The dual-mode setup working as designed |
| NB01 / NB02 | a quiet `pip install zipfile-deflate64` | Happens **only** if the `unzip` tool is missing on the serverless image |
| NB01 | `Done <date>` for 66 days | 64 planned days + 2 extra days inside the third zip (it runs to Jun 14) |
| NB04 / NB99 | metrics that differ in the last decimal from the local run | Different library versions; NB99's tolerances absorb this and should still show **62 of 62 PASS** |
| NB05 | two streaming queries that each process 21 micro-batches, then stop | `trigger(availableNow=True)` replays the 21 daily files and ends; staging writes one file per second on Databricks (about 25 s) so files arrive in date order |
| NB05 | latency and wall-clock numbers that differ from the local run | Timing depends on the machine; parity, benchmark and counts must be identical |

A complete run creates these Delta tables in `workspace.group2_dynamic_speed_limits_hwy401`: `loop_5min`, `corridor_5min`, `i5_features`, `i5_synthetic_rain`, `i5_synthetic_config`, `hwy401_hourly_synth`, `hwy401_atri_links`, `hwy401_atri_hourly`, `i5_test_predictions`, `i5_benchmark`, `i5_condition_effects`, `hwy401_recommended`, plus the model file `raw_data/models/i5_speed_model.joblib`.

---

## 3. Sharing the Databricks workspace with teammates

### 3.1 Option A (preferred) - one shared Free Edition workspace
**Step 1 - GitHub access (Jorge).** The repository is private: GitHub -> repository -> **Settings** -> **Collaborators** -> **Add people** -> add Su Myat, Shun Lei and Gustavo (they accept the email invitation).

**Step 2 - Workspace access (Jorge).** Databricks -> avatar -> **Settings** -> **Identity and access** -> **Users** -> **Manage** -> **Add user** -> enter each teammate's email. Each teammate then signs in at the same workspace URL with that email (one-time code, Google or Microsoft).

**Step 3 - Data permissions (Jorge).** In the SQL Editor, replace the three emails and run:

```sql
-- Let teammates see the catalog
GRANT USE CATALOG ON CATALOG workspace TO `su.myat@example.com`;
GRANT USE CATALOG ON CATALOG workspace TO `shun.lei@example.com`;
GRANT USE CATALOG ON CATALOG workspace TO `gustavo@example.com`;

-- Read and write the project schema: tables (SELECT / MODIFY / CREATE TABLE) and the raw_data volume
GRANT USE SCHEMA, SELECT, MODIFY, CREATE TABLE, READ VOLUME, WRITE VOLUME
  ON SCHEMA workspace.group2_dynamic_speed_limits_hwy401 TO `su.myat@example.com`;
GRANT USE SCHEMA, SELECT, MODIFY, CREATE TABLE, READ VOLUME, WRITE VOLUME
  ON SCHEMA workspace.group2_dynamic_speed_limits_hwy401 TO `shun.lei@example.com`;
GRANT USE SCHEMA, SELECT, MODIFY, CREATE TABLE, READ VOLUME, WRITE VOLUME
  ON SCHEMA workspace.group2_dynamic_speed_limits_hwy401 TO `gustavo@example.com`;

-- Simpler alternative (full control of the project schema only):
-- GRANT ALL PRIVILEGES ON SCHEMA workspace.group2_dynamic_speed_limits_hwy401 TO `su.myat@example.com`;
```

Privileges granted on the schema apply to every table and to the `raw_data` volume inside it. Running a `GRANT` that already exists is harmless. Check with `SHOW GRANTS ON SCHEMA workspace.group2_dynamic_speed_limits_hwy401;`.

**Step 4 - Each teammate's own Git folder (team Git rule).**
1. Each teammate links **their own** GitHub token (2.4, steps 1-2, **classic** token) and clones the repo into **their own** `/Workspace/Users/<teammate-email>/` folder (2.4, step 3). Do **not** clone into `/Workspace/Shared` or use Jorge's Git folder: a Git folder has one active branch for everyone who opens it, so a branch switch or pull by one person changes the notebooks under everyone else. One Git folder per person, all on the same workspace and the same data.
2. In the Git folder, click the branch name (top) -> **Create branch** -> work on your own branch, for example `nb06-dashboard` or `report-figures`.
3. Commit and push from the same Git dialog, then open a **Pull Request** on GitHub so Jorge can review and merge.

Everyone edits notebooks **in their own Git folder and branch** (nobody overwrites anyone else's edits), while everyone reads the **same** uploaded `raw_data` volume and the **same** Delta tables (`loop_5min`, `corridor_5min`, ...).

> **Concurrency rule:** NB01-NB05 *overwrite* shared tables (NB05 also resets the shared replay files and checkpoints under `raw_data/_stream_in` and `raw_data/_stream_chk`). Only one person (Jorge) runs NB01-NB05 on the shared schema, and never two people at the same time. Once the tables exist, teammates working on the dashboard (NB06) or the report only need to **read** them - just run NB99 to confirm they are complete (62 of 62 PASS).

### 3.2 Option B (fallback) - individual Free Edition workspaces
Use this if a workspace invitation does not work or the shared serverless quota becomes a bottleneck.
1. Each teammate signs up for their own Free Edition (2.1) and runs the same two SQL lines (2.2).
2. Get the 11 zips without re-downloading: Jorge shares his local `Data/raw_data/*.zip` (3.46 GB) through OneDrive or Google Drive, or the teammate runs the download scripts (4.3).
3. Upload the 11 zips (2.3), clone the repo into their workspace (2.4, after Jorge adds them as a GitHub collaborator) and run NB01 -> NB05 -> NB99 (2.5).
4. Push work to a personal branch and open a Pull Request, exactly as in Option A. Each workspace has its own tables, so there is no concurrency risk.

---

## 4. Local setup in VS Code (for any teammate)

### 4.1 Prerequisites
| Tool | Version | Where to get it | Check |
|---|---|---|---|
| Git | any recent | `https://git-scm.com` (Windows: includes **Git Bash**, used below) | `git --version` |
| Python | **3.12.3** | `https://www.python.org/downloads/release/python-3123/` or `uv python install 3.12.3` | `python --version` |
| Java (JDK) | **21** | Eclipse Temurin 21: `https://adoptium.net` (macOS: `brew install --cask temurin@21`) | `java -version` shows 21 |
| Hadoop `winutils` | **Windows only** | `winutils.exe` + `hadoop.dll` for Hadoop 3.3+ (community builds, e.g. `https://github.com/cdarlint/winutils`), placed in `<HADOOP_HOME>\bin` | `<HADOOP_HOME>\bin\winutils.exe` exists |
| VS Code | with the **Python** and **Jupyter** extensions | `https://code.visualstudio.com` | - |

### 4.2 Clone the repo, create the environment, register the kernel
```bash
git clone https://github.com/JorgeRPMHS/UNFC-ADA-DAMO_630_4-Group2_A2.git
cd UNFC-ADA-DAMO_630_4-Group2_A2

# with uv (recommended)
uv venv .venv --python 3.12.3
uv pip install --python .venv pyspark==4.3.0 pandas==2.3.3 numpy==2.3.4 pyarrow==21.0.0 scipy==1.16.3 \
    scikit-learn==1.7.2 joblib==1.5.2 matplotlib==3.10.6 ipykernel nbconvert

# or with plain pip
python -m venv .venv
# Windows: .venv\Scripts\activate        macOS/Linux: source .venv/bin/activate
pip install pyspark==4.3.0 pandas==2.3.3 numpy==2.3.4 pyarrow==21.0.0 scipy==1.16.3 \
    scikit-learn==1.7.2 joblib==1.5.2 matplotlib==3.10.6 ipykernel nbconvert

# register the Jupyter kernel with the exact name the notebooks use
# Windows: .venv\Scripts\python   macOS/Linux: .venv/bin/python
.venv/bin/python -m ipykernel install --user --name ada-group2_a2 --display-name "Python (ADA-Group2_A2)"
```
`.venv/` is git-ignored. These are the versions checked by cell A.1 (each notebook checks the subset it uses), and they are **exactly the versions Databricks Serverless ships** (checked on 2026-12-03), so local and cloud runs fit the same models. seaborn is not used: Serverless does not include it, so the notebooks draw their heatmaps with plain matplotlib.

### 4.3 Download the data into `Data/raw_data/`
Run from the repository root (Git Bash on Windows, Terminal on macOS/Linux). The scripts take `--out` and skip files you already have.

```bash
python download_i5.py      --out Data/_downloads/seattle_i5_2011   # 10 files, about 3.6 GB
python download_ontario.py --out Data/_downloads/ontario_401       # 17 files, about 690 MB, no manual downloads

# assemble the 11 files of the volume root
mkdir -p Data/raw_data
mv Data/_downloads/seattle_i5_2011/{2011-*,CabinetsInfo_and_LoopsInfo,CorrectionFactors,Seattle_Weather,Seattle_Incidents}.zip Data/raw_data/
unzip -j Data/_downloads/seattle_i5_2011/Seattle_VariableMessageSigns.zip WSDOT_ATM.zip -d Data/raw_data/
python -c "import shutil; shutil.make_archive('Data/raw_data/ontario_401', 'zip', 'Data/_downloads', 'ontario_401')"
ls Data/raw_data    # must list the 11 files of section 2.3
```
(The downloads are written to `Data/_downloads/` first because two files need one extra step: `WSDOT_ATM.zip` comes out of `Seattle_VariableMessageSigns.zip`, and the Ontario files are packed into `ontario_401.zip`. Pointing the scripts straight at `Data/raw_data` would leave those two files in the wrong form.)

### 4.4 Exact path replacements (Jorge's computer -> your computer)

**You never need to edit a data path.** `PROJECT_ROOT`, `RAW_DIR` and `WAREHOUSE_DIR` are auto-detected as the folder that contains `README.md` and `Data/`, so they work wherever you clone the repo (just open the repo folder in VS Code). The only machine-specific values are the Java / Hadoop locations and, optionally, memory:

| Where | Setting | On Jorge's computer | What you do - **recommended: no code edit** (OS environment variable) | Alternative: direct notebook edit |
|---|---|---|---|---|
| `NB01`-`NB05`, `NB99`, cell **A.2** | `JAVA_HOME` | default `J:\Environments\jdk-21\jdk-21.0.13.1+2` (used only if `JAVA_HOME` is unset and that folder exists) | Windows (PowerShell, then restart VS Code): `[Environment]::SetEnvironmentVariable("JAVA_HOME", "C:\Program Files\Eclipse Adoptium\jdk-21.0.x-hotspot", "User")`<br>macOS (`~/.zshrc`): `export JAVA_HOME=$(/usr/libexec/java_home -v 21)`<br>Linux (`~/.bashrc`): `export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64` | Replace the `JAVA_HOME` default string in cell A.2 with your JDK 21 folder (all six notebooks) |
| `NB01`-`NB05`, `NB99`, cell **A.2** | `HADOOP_HOME` (**Windows only**) | default `J:\Environments\hadoop` (must contain `bin\winutils.exe` and `bin\hadoop.dll`) | PowerShell: `[Environment]::SetEnvironmentVariable("HADOOP_HOME", "C:\hadoop", "User")` and restart VS Code. **macOS / Linux: nothing to do** (skipped automatically) | Replace the `HADOOP_HOME` default string in cell A.2 |
| `NB01`-`NB05`, `NB99`, cell **A.2** | `SPARK_DRIVER_MEMORY` (optional) | not set -> `8g` | 8 GB laptop: PowerShell `[Environment]::SetEnvironmentVariable("SPARK_DRIVER_MEMORY", "4g", "User")`; macOS/Linux `export SPARK_DRIVER_MEMORY=4g` | Change `"8g"` in `os.environ.get("SPARK_DRIVER_MEMORY", "8g")` |
| `NB01`-`NB05`, `NB99`, cell **A.1** | comment `uv environment J:\Environments\ADA-Group2_A2` | documentation only | nothing - no effect on the code | optional: update the comment to your environment path |

Cell A.2 prints `JAVA_HOME`, `HADOOP_HOME` (Windows) and `Driver memory` when it runs locally, so you can confirm your settings in one glance. On macOS, start VS Code from a terminal (`code .`) so it inherits variables set in `~/.zshrc`.

### 4.5 Run
Open the repo folder in VS Code -> open `NB01_ingest_aggregate.ipynb` -> **Select Kernel** -> `Python (ADA-Group2_A2)` -> **Run All**. Then `NB02` -> `NB03` -> `NB04` -> `NB05` -> `NB99`. Expected: NB99 prints **62 of 62 checks PASS**. Close a notebook's kernel before starting the next if you are short on RAM (each kernel holds its own Spark).

### 4.6 Troubleshooting
| Symptom | Fix |
|---|---|
| `UnsupportedClassVersionError`, or Spark fails to start / `JAVA_GATEWAY_EXITED` | `java -version` must show **21** (Spark 4.3 needs Java 17 or 21). Set `JAVA_HOME` to a JDK 21 folder and restart VS Code |
| Windows: `HADOOP_HOME and hadoop.home.dir are unset`, `winutils.exe not found` or `UnsatisfiedLinkError ... NativeIO$Windows` | Put `winutils.exe` **and** `hadoop.dll` in `<HADOOP_HOME>\bin`, set `HADOOP_HOME`, restart VS Code. Cell A.2 prints the `HADOOP_HOME` it uses |
| `StopIteration` in cell A.2 | VS Code was not opened at the repo folder, or `Data/` does not exist yet: open the folder that holds `README.md` and create `Data/raw_data/` (4.3) |
| `FileNotFoundError: Please ensure '<file>' is in .../Data/raw_data` | One of the 11 zips is missing or misnamed - compare `ls Data/raw_data` with the table in 2.3 |
| macOS: `SSL: CERTIFICATE_VERIFY_FAILED` in `download_ontario.py` | Run `/Applications/Python 3.12/Install Certificates.command` (python.org installer), or `pip install certifi` and `export SSL_CERT_FILE=$(python -m certifi)`, then rerun |
| `Python worker failed to connect back` | Make sure the notebook uses the `Python (ADA-Group2_A2)` kernel; cell A.2 points Spark's workers at that same Python |
| `OutOfMemoryError` / very slow NB03 | Set `SPARK_DRIVER_MEMORY=4g` (or 6g), close other kernels and browsers; NB03 parses a 614 MB GeoJSON in Python and needs about 3-4 GB on its own |
| `Service 'SparkUI' could not bind on port 4040` | Harmless warning: another Spark session is open; Spark uses the next port (4041) |
| A notebook "hangs" on its first cell | The first Spark start can take 20-60 s; check that no other kernel is still running NB01 |

---

*Questions or something not working? Open an issue in the GitHub repository or message Jorge with the cell number and the full error text.*
