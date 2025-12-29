# Dublin Festive Footfall Pulse (Data Engineering + Power BI)

![Dashboard Preview](docs/screenshots/01_overview.png)

## Problem
Dublin city-centre experiences strong seasonal surges in pedestrian traffic, but it’s hard to quantify **where**, **when**, and **how big** those surges are — and how reliable the data is — without a repeatable pipeline and transparent data-quality checks.

## Goal
Build an automated analytics pipeline (ingest → model → QA → exports → dashboard) that enables:
- identifying the busiest counters/streets during December,
- quantifying festive uplift vs a baseline (v1: Dec 2024 vs Dec 2023),
- finding peak vs quiet hours by location,
- and surfacing a clear **Data Health** layer (missing hours, duplicates, invalids, refresh/run metadata).

---

## What I built
### Pipeline (local prototype; Azure-ready design)
- Python ETL into DuckDB using a clear **raw → staging → curated** approach
- Star-schema model for BI
- Automated data-quality checks written to audit tables
- Power BI-ready exports (CSV + Parquet)

### Curated model (DuckDB)
**Dimensions**
- `dim_datetime` — date/hour/day-of-week/month/year
- `dim_counter` — counter name, direction, lat/long where available

**Fact**
- `fact_footfall_hourly` — hourly footfall counts by counter + timestamp

### Data Quality / Audit layer
Checks implemented and exposed to BI:
- **Completeness**: expected 24 hours per counter per day → missing-hour records logged
- **Uniqueness**: duplicates on (counter, timestamp)
- **Validity**: null/negative counts
- **Refresh metadata**: run_id persisted and displayed in the dashboard

Power BI-friendly DQ output:
- `vw_data_health`

---

## Analytics layer (views)
Key views exported for BI:
- `vw_festive_kpis` — December totals + peak hour + quiet hour per counter/year
- `vw_uplift_dec_2024_vs_2023` — uplift ratio + absolute uplift (Baseline A)
- `vw_christmas_week_compare` — Dec 18–31 vs Dec 1–17 comparison
- `vw_december_hourly` — hourly December facts for time patterns/heatmaps
- `vw_data_health` — DQ metrics per counter (missing hours, duplicates, invalids)

Exports are generated here:
- `data/curated/exports/` (CSV + Parquet)

---

## Power BI dashboard
PBIX:
- `powerbi/Dublin_Festive_Footfall_Pulse.pbix`

### Page 1 — Executive Overview (December patterns + Data Health)
- Total footfall (Dec), avg hourly footfall, direction split
- Top busiest counters (Dec)
- Growth vs Impact scatter (YoY)
- Average footfall by hour (December)
- Peak/quiet hours table
- DQ run id + missing hours indicators

![Executive Overview](docs/screenshots/01_overview.png)

### Page 2 — Uplift Story (Dec 2024 vs Dec 2023)
- YoY totals + absolute and % change
- Top gainers vs top decliners (YoY uplift)
- Growth vs Impact scatter (relative vs absolute change)
- YoY change distribution (histogram)
- Drivers / key influencers
- YoY change ledger table

![Uplift Story](docs/screenshots/02_uplift.png)

---

## Data sources
- Primary: Dublin City Council / NTA pedestrian footfall counters (hourly dataset)
- Reference: Counter locations (lat/long)

**Note on 2025:** Public footfall data is partial for 2025 (published only up to early June), so festive uplift analysis in v1 uses a full December baseline (Dec 2024 vs Dec 2023).

---

## Repo structure
```text
dublin-festive-footfall-pulse/
  data/
    curated/
      footfall.duckdb
      exports/
        vw_festive_kpis.csv
        vw_uplift_dec_2024_vs_2023.csv
        vw_christmas_week_compare.csv
        vw_data_health.csv
        vw_december_hourly.csv
  docs/
    screenshots/
      01_overview.png
      02_uplift.png
  powerbi/
    Dublin_Festive_Footfall_Pulse.pbix
  src/
    etl/
      00_init_db.py
      01_load_staging.py
      02_build_curated.py
      03_data_quality.py
      04_analytics_views.py
      05_export_powerbi.py
  requirements.txt
  README.md


yaml
Copy code

---

## How to run (end-to-end)

### 1) Create venv + install deps
```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

2) Run the pipeline
python -m src.etl.00_init_db
python -m src.etl.01_load_staging
python -m src.etl.02_build_curated
python -m src.etl.03_data_quality
python -m src.etl.04_analytics_views
python -m src.etl.05_export_powerbi

3) Load Power BI
In Power BI Desktop:

Get Data → Text/CSV

Load exported files from: data/curated/exports/

Recommended tables:

vw_festive_kpis.csv

vw_uplift_dec_2024_vs_2023.csv

vw_christmas_week_compare.csv

vw_data_health.csv

vw_december_hourly.csv

KPI definitions (v1)
Festive window: Dec 1–31

Baseline (v1): Same date range previous year (Dec 2024 vs Dec 2023)

Uplift ratio: (Dec 2024 total − Dec 2023 total) / Dec 2023 total

Peak hour: hour with highest average footfall in December (per counter)

Quiet hour: hour with lowest average footfall in December (per counter)

Limitations & next steps
Location coverage is partial (subset of counters have lat/long)

Add outlier flagging (spike/drop detection) as a DQ enhancement

Add multi-year baseline (such as 3-year average) for more stable uplift comparisons


I built an end-to-end pipeline that ingests Dublin pedestrian footfall data, models it into a star schema, runs automated data-quality checks with audit metadata, and delivers a Power BI dashboard that quantifies December uplift vs a baseline and highlights busiest counters plus peak/quiet hours — with a transparent Data Health layer.