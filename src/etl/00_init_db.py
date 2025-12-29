import duckdb
from src.config import (
    DUCKDB_PATH,
    DATA_CURATED,
    EXPORTS,
    FOOTFALL_2023,
    FOOTFALL_2024,
    LOCATIONS_CSV,
    MAP_2023,
    MAP_2024,
)

def main():
    # Create folders if missing
    DATA_CURATED.mkdir(parents=True, exist_ok=True)
    EXPORTS.mkdir(parents=True, exist_ok=True)

    # Sanity check input files
    inputs = [FOOTFALL_2023, FOOTFALL_2024, LOCATIONS_CSV, MAP_2023, MAP_2024]
    missing = [str(p) for p in inputs if not p.exists()]
    if missing:
        raise FileNotFoundError("Missing required files:\n" + "\n".join(missing))

    # Create/connect DB
    con = duckdb.connect(str(DUCKDB_PATH))
    con.execute("SELECT 1;")
    con.close()

    print(f"OK: DuckDB initialized at {DUCKDB_PATH}")

if __name__ == "__main__":
    main()
