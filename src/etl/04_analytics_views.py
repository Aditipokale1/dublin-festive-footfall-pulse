import duckdb
from src.config import DUCKDB_PATH

def main():
    con = duckdb.connect(str(DUCKDB_PATH))

    # 1) December hourly view (both years)
    con.execute("DROP VIEW IF EXISTS vw_december_hourly")
    con.execute("""
        CREATE VIEW vw_december_hourly AS
        SELECT
            f.ts,
            f.year,
            dt.date,
            dt.hour,
            dt.weekday_name,
            dc.counter_key,
            dc.counter_name,
            dc.direction,
            dc.latitude,
            dc.longitude,
            f.footfall_count
        FROM fact_footfall_hourly f
        JOIN dim_datetime dt ON dt.datetime_key = f.datetime_key
        JOIN dim_counter dc ON dc.counter_key = f.counter_key
        WHERE dt.month = 12
    """)

    # 2) Festive KPIs per counter/year for December
    # - total, average per hour, peak hour (max avg), quiet hour (min avg)
    con.execute("DROP VIEW IF EXISTS vw_festive_kpis")
    con.execute("""
        CREATE VIEW vw_festive_kpis AS
        WITH hourly_avg AS (
            SELECT
                year,
                counter_key,
                counter_name,
                direction,
                latitude,
                longitude,
                hour,
                AVG(footfall_count) AS avg_count
            FROM vw_december_hourly
            GROUP BY 1,2,3,4,5,6,7
        ),
        peak AS (
            SELECT DISTINCT
                year,
                counter_key,
                FIRST_VALUE(hour) OVER w AS peak_hour,
                FIRST_VALUE(avg_count) OVER w AS peak_hour_avg
            FROM hourly_avg
            WINDOW w AS (PARTITION BY year, counter_key ORDER BY avg_count DESC, hour ASC)
        ),
        quiet AS (
            SELECT DISTINCT
                year,
                counter_key,
                FIRST_VALUE(hour) OVER w AS quiet_hour,
                FIRST_VALUE(avg_count) OVER w AS quiet_hour_avg
            FROM hourly_avg
            WINDOW w AS (PARTITION BY year, counter_key ORDER BY avg_count ASC, hour ASC)
        )
        SELECT
            d.year,
            d.counter_key,
            d.counter_name,
            d.direction,
            d.latitude,
            d.longitude,
            SUM(d.footfall_count) AS dec_total_footfall,
            AVG(d.footfall_count) AS dec_avg_hourly_footfall,
            p.peak_hour,
            p.peak_hour_avg,
            q.quiet_hour,
            q.quiet_hour_avg
        FROM vw_december_hourly d
        JOIN peak p ON p.year = d.year AND p.counter_key = d.counter_key
        JOIN quiet q ON q.year = d.year AND q.counter_key = d.counter_key
        GROUP BY 1,2,3,4,5,6,9,10,11,12
    """)

    # 3) Uplift view: Dec 2024 vs Dec 2023 (Baseline A)
    con.execute("DROP VIEW IF EXISTS vw_uplift_dec_2024_vs_2023")
    con.execute("""
        CREATE VIEW vw_uplift_dec_2024_vs_2023 AS
        WITH k24 AS (
            SELECT * FROM vw_festive_kpis WHERE year = 2024
        ),
        k23 AS (
            SELECT * FROM vw_festive_kpis WHERE year = 2023
        )
        SELECT
            k24.counter_key,
            k24.counter_name,
            k24.direction,
            k24.latitude,
            k24.longitude,
            k23.dec_total_footfall AS dec_total_2023,
            k24.dec_total_footfall AS dec_total_2024,
            CASE
                WHEN k23.dec_total_footfall = 0 THEN NULL
                ELSE (k24.dec_total_footfall - k23.dec_total_footfall) * 1.0 / k23.dec_total_footfall
            END AS uplift_ratio,
            (k24.dec_total_footfall - k23.dec_total_footfall) AS uplift_absolute
        FROM k24
        JOIN k23
          ON k24.counter_name = k23.counter_name
         AND k24.direction = k23.direction
    """)

    # 4) Christmas week compare (Dec 18-31 vs Dec 1-17) within same year
    con.execute("DROP VIEW IF EXISTS vw_christmas_week_compare")
    con.execute("""
        CREATE VIEW vw_christmas_week_compare AS
        WITH dec AS (
            SELECT
                year,
                counter_key,
                counter_name,
                direction,
                latitude,
                longitude,
                date,
                footfall_count
            FROM vw_december_hourly
        ),
        w1 AS (
            SELECT
                year, counter_key,
                SUM(footfall_count) AS total_1_17
            FROM dec
            WHERE EXTRACT('day' FROM date) BETWEEN 1 AND 17
            GROUP BY 1,2
        ),
        w2 AS (
            SELECT
                year, counter_key,
                SUM(footfall_count) AS total_18_31
            FROM dec
            WHERE EXTRACT('day' FROM date) BETWEEN 18 AND 31
            GROUP BY 1,2
        )
        SELECT
            d.year,
            d.counter_key,
            d.counter_name,
            d.direction,
            d.latitude,
            d.longitude,
            w1.total_1_17,
            w2.total_18_31,
            CASE
                WHEN w1.total_1_17 = 0 THEN NULL
                ELSE (w2.total_18_31 - w1.total_1_17) * 1.0 / w1.total_1_17
            END AS christmas_week_vs_early_dec_ratio
        FROM (SELECT DISTINCT year, counter_key, counter_name, direction, latitude, longitude FROM dec) d
        LEFT JOIN w1 ON w1.year = d.year AND w1.counter_key = d.counter_key
        LEFT JOIN w2 ON w2.year = d.year AND w2.counter_key = d.counter_key
    """)

    # Quick sanity prints
    print("OK: vw_december_hourly rows =", con.execute("SELECT COUNT(*) FROM vw_december_hourly").fetchone()[0])
    print("OK: vw_festive_kpis rows =", con.execute("SELECT COUNT(*) FROM vw_festive_kpis").fetchone()[0])
    print("OK: vw_uplift_dec_2024_vs_2023 rows =", con.execute("SELECT COUNT(*) FROM vw_uplift_dec_2024_vs_2023").fetchone()[0])
    print("OK: vw_christmas_week_compare rows =", con.execute("SELECT COUNT(*) FROM vw_christmas_week_compare").fetchone()[0])

    con.close()

if __name__ == "__main__":
    main()
