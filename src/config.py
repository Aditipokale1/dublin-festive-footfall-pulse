from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_RAW = PROJECT_ROOT / "data" / "raw"
DATA_REF = PROJECT_ROOT / "data" / "reference"
DATA_CURATED = PROJECT_ROOT / "data" / "curated"
EXPORTS = DATA_CURATED / "exports"
DOCS = PROJECT_ROOT / "docs"

DUCKDB_PATH = DATA_CURATED / "footfall.duckdb"

FOOTFALL_2023 = DATA_RAW / "footfall_2023.csv"
FOOTFALL_2024 = DATA_RAW / "footfall_2024.csv"
LOCATIONS_CSV = DATA_REF / "counter_locations.csv"

MAP_2023 = DOCS / "counter_column_map_2023.csv"
MAP_2024 = DOCS / "counter_column_map_2024.csv"
