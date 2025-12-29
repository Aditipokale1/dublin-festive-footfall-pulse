import duckdb
from src.config import DUCKDB_PATH

def main():
    con = duckdb.connect(str(DUCKDB_PATH))

    # 1) Clean counter names (remove bracket notes + normalize spacing)
    # We'll create a curated staging view first.
    con.execute("DROP VIEW IF EXISTS v_footfall_clean")
    con.execute(r"""
        CREATE VIEW v_footfall_clean AS
        SELECT
            ts,
            year,
            raw_column,
            direction,
            footfall_count,
            base_counter,

            -- Clean: remove anything in parentheses (e.g., "(Missing from Site)")
            TRIM(REGEXP_REPLACE(base_counter, '\s*\(.*?\)\s*', ' ')) AS counter_name_clean_1,

            -- Clean: remove trailing "Pedestrian"/"Pedestrians" text if present
            TRIM(
                REGEXP_REPLACE(
                    REGEXP_REPLACE(base_counter, '\s*\(.*?\)\s*', ' '),
                    '(?i)\s+Pedestrian(s)?\s*$',
                    ''
                )
            ) AS counter_name_clean,

            -- A stable id (name + direction)
            LOWER(
                REGEXP_REPLACE(
                    TRIM(
                        REGEXP_REPLACE(
                            REGEXP_REPLACE(base_counter, '\s*\(.*?\)\s*', ' '),
                            '(?i)\s+Pedestrian(s)?\s*$',
                            ''
                        )
                    ),
                    '\s+',
                    ' '
                )
            ) AS counter_name_norm
        FROM stg_footfall_long
        WHERE footfall_count IS NOT NULL
    """)

    # 2) dim_datetime
    con.execute("DROP TABLE IF EXISTS dim_datetime")
    con.execute("""
        CREATE TABLE dim_datetime AS
        SELECT
            ROW_NUMBER() OVER (ORDER BY ts) AS datetime_key,
            ts,
            CAST(ts AS DATE) AS date,
            EXTRACT('hour' FROM ts) AS hour,
            EXTRACT('dow' FROM ts) AS day_of_week,
            STRFTIME(ts, '%A') AS weekday_name,
            EXTRACT('week' FROM ts) AS week_of_year,
            EXTRACT('month' FROM ts) AS month,
            STRFTIME(ts, '%B') AS month_name,
            EXTRACT('year' FROM ts) AS year
        FROM (SELECT DISTINCT ts FROM v_footfall_clean)
    """)

    # 3) dim_counter (counter + direction)
    con.execute("DROP TABLE IF EXISTS dim_counter")
    con.execute("""
        CREATE TABLE dim_counter AS
        SELECT
            ROW_NUMBER() OVER (ORDER BY counter_name_norm, direction) AS counter_key,
            counter_name_clean AS counter_name,
            counter_name_norm,
            direction
        FROM (
            SELECT DISTINCT counter_name_clean, counter_name_norm, direction
            FROM v_footfall_clean
        )
    """)

    # 4) Optional: attempt join to locations (best effort)
    # Your locations file has: "Counter Locations", "Latitude", "Longitude"
    # We'll try to match on a normalized name. Some won't match; that's okay.
    con.execute("DROP VIEW IF EXISTS v_locations_norm")
    con.execute(r"""
        CREATE VIEW v_locations_norm AS
        SELECT
            *,
            LOWER(REGEXP_REPLACE(TRIM("Counter Locations"), '\s+', ' ')) AS loc_name_norm
        FROM stg_locations
    """)

    # Add lat/long columns to dim_counter (nullable)
    con.execute("ALTER TABLE dim_counter ADD COLUMN IF NOT EXISTS latitude DOUBLE")
    con.execute("ALTER TABLE dim_counter ADD COLUMN IF NOT EXISTS longitude DOUBLE")

    con.execute("""
        UPDATE dim_counter d
        SET latitude = l.Latitude,
            longitude = l.Longitude
        FROM v_locations_norm l
        WHERE d.counter_name_norm = l.loc_name_norm
    """)

    # 5) fact_footfall_hourly
    con.execute("DROP TABLE IF EXISTS fact_footfall_hourly")
    con.execute("""
        CREATE TABLE fact_footfall_hourly AS
        SELECT
            dt.datetime_key,
            dc.counter_key,
            f.year,
            f.ts,
            f.raw_column,
            f.footfall_count
        FROM v_footfall_clean f
        JOIN dim_datetime dt ON dt.ts = f.ts
        JOIN dim_counter dc ON dc.counter_name_norm = f.counter_name_norm
                          AND dc.direction = f.direction
    """)

    # 6) Prints for sanity
    print("OK: dim_datetime =", con.execute("SELECT COUNT(*) FROM dim_datetime").fetchone()[0])
    print("OK: dim_counter  =", con.execute("SELECT COUNT(*) FROM dim_counter").fetchone()[0])
    print("OK: fact_footfall_hourly =", con.execute("SELECT COUNT(*) FROM fact_footfall_hourly").fetchone()[0])

    # How many counters got lat/long?
    matched = con.execute("""
        SELECT COUNT(*) FROM dim_counter
        WHERE latitude IS NOT NULL AND longitude IS NOT NULL
    """).fetchone()[0]
    total = con.execute("SELECT COUNT(*) FROM dim_counter").fetchone()[0]
    print(f"OK: counters with lat/long = {matched} / {total}")

    con.close()

if __name__ == "__main__":
    main()
