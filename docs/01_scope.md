# Step 1 — Scope & Success Criteria

## Project name
**Dublin Festive Footfall Pulse**

## Problem statement
Dublin city-centre experiences strong seasonal surges in pedestrian traffic, but it’s hard to quantify **where**, **when**, and **how big** those surges are without a repeatable pipeline and trustworthy data checks.

## Goal
Build an automated analytics pipeline (**data ingest → model → QA → dashboard**) that lets a user:
- identify the busiest locations during the festive season,
- quantify uplift vs baseline, and
- view data quality + refresh status transparently.

## Key questions the dashboard must answer
- Which counters/streets have the highest total footfall in December?
- Which counters show the largest festive uplift vs baseline?
- What are the peak hours and the quiet hour to shop by location?
- How does Christmas week differ from a normal December week?

## Analysis windows (fixed for v1)
- **Festive season:** Dec 1–Dec 31 (selected year)
- **Christmas week:** Dec 18–Dec 31
- **Key dates to highlight:** Dec 24, Dec 25, Dec 26, Dec 31

## Baseline definition (v1)
Use **Baseline A** (simple, recruiter-friendly):
- **Baseline A (recommended):** same date range, previous year  
  Example: **Dec 2024 vs Dec 2023**

Optional later:
- **Baseline B:** average of the last 3 years

## Datasets in scope (v1)
- **Pedestrian Footfall DCC (hourly)** as the primary dataset
- **Counter locations (lat/long)** for mapping  
  **Note:** 2025 is partial (up to early June), so festive analysis uses full-year 2018–2024 for baselines.

## Out of scope (v1)
- Predicting future footfall (ML forecasting)
- Explaining causality (events, tourism, retail campaigns)
- Real-time ingestion (can be added later as an extension)

## Success criteria (Definition of Done)
The project is “done” when you have:

### Data pipeline
- Automated ingestion to a raw storage layer
- Curated modeled tables (location + datetime dimensions, hourly fact table)

### Data quality
Checks implemented and logged for:
- missing hours
- duplicates
- invalid values (negative / non-integer)

Plus:
- A **Data Health** dataset that Power BI can display

### Analytics
- Uplift metric implemented and documented
- Peak hour + quiet hour per location implemented

### Power BI
At least 4 pages:
- Overview KPIs
- Dublin map
- Hourly heatmap
- Data Health

### Reproducibility
README contains:
- problem statement
- architecture
- data sources
- model
- DQ rules
- screenshots
