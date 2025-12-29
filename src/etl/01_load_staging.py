import duckdb
import pandas as pd

from src.config import (
    DUCKDB_PATH,
    FOOTFALL_2023,
    FOOTFALL_2024,
    LOCATIONS_CSV,
    MAP_2023,
    MAP_2024,
)

def load_counter_maps(con: duckdb.DuckDBPyConnection):
    # Read maps. The first column header may include a UTF-8 BOM; pandas handles it with utf-8-sig.
    m23 = pd.read_csv(MAP_2023, encoding="utf-8-sig")
    m24 = pd.read_csv(MAP_2024, encoding="utf-8-sig")

    con.execute("DROP TABLE IF EXISTS stg_counter_map_2023")
    con.execute("DROP TABLE IF EXISTS stg_counter_map_2024")

    con.register("m23_df", m23)
    con.register("m24_df", m24)

    con.execute("""
        CREATE TABLE stg_counter_map_2023 AS
        SELECT
            TRIM(raw_column) AS raw_column,
            TRIM(base_counter) AS base_counter,
            UPPER(TRIM(direction)) AS direction
        FROM m23_df
    """)

    con.execute("""
        CREATE TABLE stg_counter_map_2024 AS
        SELECT
            TRIM(raw_column) AS raw_column,
            TRIM(base_counter) AS base_counter,
            UPPER(TRIM(direction)) AS direction
        FROM m24_df
    """)

def load_locations(con: duckdb.DuckDBPyConnection):
    # Locations file has a BOM sometimes; use utf-8-sig
    loc = pd.read_csv(LOCATIONS_CSV, encoding="utf-8-sig")

    con.execute("DROP TABLE IF EXISTS stg_locations")
    con.register("loc_df", loc)

    # Keep columns as-is for now; we’ll normalize names in Step 5
    con.execute("""
        CREATE TABLE stg_locations AS
        SELECT * FROM loc_df
    """)

def create_long_from_csv(con: duckdb.DuckDBPyConnection, csv_path: str, map_table: str, year: int):
    """
    Unpivot wide CSV into long format using DuckDB UNPIVOT.
    Robust to:
      - trailing spaces / weird header names
      - mixed inferred types across counter columns (BIGINT vs VARCHAR)
    Approach:
      - read CSV as-is
      - build a SELECT list that casts every counter column to VARCHAR
      - UNPIVOT on that uniform type
      - TRY_CAST to BIGINT after unpivot
    """

    def qident(name: str) -> str:
        return '"' + name.replace('"', '""') + '"'

    # Base raw view
    con.execute(f"""
        CREATE OR REPLACE VIEW v_raw_{year} AS
        SELECT * FROM read_csv_auto('{csv_path}', header=true, normalize_names=false)
    """)

    # Get DuckDB's actual columns
    info = con.execute(f"PRAGMA table_info('v_raw_{year}')").fetchall()
    cols = [row[1] for row in info]

    # Find Time column
    time_col = None
    for c in cols:
        if c.strip().lower() == "time":
            time_col = c
            break
    if time_col is None:
        raise ValueError(f"Could not find a 'Time' column in {csv_path}. Found: {cols[:5]}")

    value_cols = [c for c in cols if c != time_col]

    # Build a typed view where every value column is VARCHAR (UNPIVOT requires same type)
    select_list = [f"{qident(time_col)} AS Time"]
    for c in value_cols:
        select_list.append(f"CAST({qident(c)} AS VARCHAR) AS {qident(c)}")

    select_sql = ",\n                ".join(select_list)

    con.execute(f"""
        CREATE OR REPLACE VIEW v_typed_{year} AS
        SELECT
                {select_sql}
        FROM v_raw_{year}
    """)

    quoted_cols = ", ".join([qident(c) for c in value_cols])

    con.execute(f"""
        INSERT INTO stg_footfall_long
        SELECT
            STRPTIME(u.Time, '%d/%m/%Y %H:%M') AS ts,
            {year} AS year,
            u.raw_column AS raw_column,
            m.base_counter AS base_counter,
            m.direction AS direction,
            TRY_CAST(u.count AS BIGINT) AS footfall_count
        FROM (
            SELECT
                Time,
                raw_column,
                count
            FROM v_typed_{year}
            UNPIVOT (count FOR raw_column IN ({quoted_cols}))
        ) u
        LEFT JOIN {map_table} m
          ON TRIM(u.raw_column) = m.raw_column
    """)



def main():
    con = duckdb.connect(str(DUCKDB_PATH))

    # Load reference tables
    load_counter_maps(con)
    load_locations(con)

    # Create/replace long staging table
    con.execute("DROP TABLE IF EXISTS stg_footfall_long")
    con.execute("""
        CREATE TABLE stg_footfall_long (
            ts TIMESTAMP,
            year INTEGER,
            raw_column VARCHAR,
            base_counter VARCHAR,
            direction VARCHAR,
            footfall_count BIGINT
        )
    """)

    # Load both years
    create_long_from_csv(con, str(FOOTFALL_2023), "stg_counter_map_2023", 2023)
    create_long_from_csv(con, str(FOOTFALL_2024), "stg_counter_map_2024", 2024)

    # Basic row counts
    total = con.execute("SELECT COUNT(*) FROM stg_footfall_long").fetchone()[0]
    null_map = con.execute("""
        SELECT COUNT(*) FROM stg_footfall_long
        WHERE base_counter IS NULL OR direction IS NULL
    """).fetchone()[0]

    print(f"OK: stg_footfall_long rows = {total:,}")
    print(f"OK: unmapped rows (base_counter/direction NULL) = {null_map:,}")

    con.close()

if __name__ == "__main__":
    main()
