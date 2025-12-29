import duckdb
from datetime import datetime
from src.config import DUCKDB_PATH

def main():
    con = duckdb.connect(str(DUCKDB_PATH))
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")

    # 0) Ensure summary table exists
    con.execute("""
        CREATE TABLE IF NOT EXISTS dq_summary (
            run_id VARCHAR,
            created_at TIMESTAMP,
            duplicate_rows BIGINT,
            negative_rows BIGINT,
            null_count_rows BIGINT,
            missing_hour_records BIGINT
        )
    """)

    # 1) Duplicates: same counter_key + timestamp appearing more than once
    con.execute("DROP TABLE IF EXISTS dq_issues_duplicates")
    con.execute("""
        CREATE TABLE dq_issues_duplicates AS
        SELECT
            counter_key,
            ts,
            COUNT(*) AS dup_count
        FROM fact_footfall_hourly
        GROUP BY 1,2
        HAVING COUNT(*) > 1
    """)

    # 2) Invalid values: negative or NULL counts (NULLs should be rare since we filtered earlier)
    con.execute("DROP TABLE IF EXISTS dq_issues_invalid_values")
    con.execute("""
        CREATE TABLE dq_issues_invalid_values AS
        SELECT
            counter_key,
            ts,
            footfall_count
        FROM fact_footfall_hourly
        WHERE footfall_count IS NULL
           OR footfall_count < 0
    """)

    # 3) Missing hours: for each counter/day, check expected 24 timestamps
    # We count how many are missing per day/counter.
    con.execute("DROP TABLE IF EXISTS dq_issues_missing_hours")
    con.execute("""
        CREATE TABLE dq_issues_missing_hours AS
        WITH base AS (
            SELECT
                counter_key,
                CAST(ts AS DATE) AS date,
                COUNT(*) AS hours_present
            FROM fact_footfall_hourly
            GROUP BY 1,2
        )
        SELECT
            counter_key,
            date,
            24 - hours_present AS hours_missing
        FROM base
        WHERE hours_present < 24
    """)

    # Summary metrics
    duplicate_rows = con.execute("SELECT COALESCE(SUM(dup_count - 1), 0) FROM dq_issues_duplicates").fetchone()[0]
    negative_rows = con.execute("SELECT COUNT(*) FROM dq_issues_invalid_values WHERE footfall_count < 0").fetchone()[0]
    null_rows = con.execute("SELECT COUNT(*) FROM dq_issues_invalid_values WHERE footfall_count IS NULL").fetchone()[0]
    missing_hour_records = con.execute("SELECT COUNT(*) FROM dq_issues_missing_hours").fetchone()[0]

    con.execute("""
        INSERT INTO dq_summary
        VALUES (?, NOW(), ?, ?, ?, ?)
    """, [run_id, duplicate_rows, negative_rows, null_rows, missing_hour_records])

    # 4) Power BI friendly view: latest run + high-level health by counter
    con.execute("DROP VIEW IF EXISTS vw_data_health")
    con.execute("""
        CREATE VIEW vw_data_health AS
        WITH latest AS (
            SELECT run_id
            FROM dq_summary
            ORDER BY created_at DESC
            LIMIT 1
        ),
        miss AS (
            SELECT
                counter_key,
                SUM(hours_missing) AS total_missing_hours,
                COUNT(*) AS days_with_missing_hours
            FROM dq_issues_missing_hours
            GROUP BY 1
        ),
        dup AS (
            SELECT
                counter_key,
                SUM(dup_count - 1) AS total_duplicate_rows
            FROM dq_issues_duplicates
            GROUP BY 1
        ),
        inv AS (
            SELECT
                counter_key,
                SUM(CASE WHEN footfall_count IS NULL THEN 1 ELSE 0 END) AS null_counts,
                SUM(CASE WHEN footfall_count < 0 THEN 1 ELSE 0 END) AS negative_counts
            FROM dq_issues_invalid_values
            GROUP BY 1
        )
        SELECT
            l.run_id,
            d.counter_key,
            d.counter_name,
            d.direction,
            d.latitude,
            d.longitude,
            COALESCE(m.total_missing_hours, 0) AS total_missing_hours,
            COALESCE(m.days_with_missing_hours, 0) AS days_with_missing_hours,
            COALESCE(du.total_duplicate_rows, 0) AS total_duplicate_rows,
            COALESCE(i.null_counts, 0) AS null_counts,
            COALESCE(i.negative_counts, 0) AS negative_counts
        FROM latest l
        CROSS JOIN dim_counter d
        LEFT JOIN miss m ON m.counter_key = d.counter_key
        LEFT JOIN dup du ON du.counter_key = d.counter_key
        LEFT JOIN inv i ON i.counter_key = d.counter_key
    """)

    print(f"OK: DQ run_id = {run_id}")
    print("OK: duplicate_rows =", duplicate_rows)
    print("OK: negative_rows  =", negative_rows)
    print("OK: null_count_rows =", null_rows)
    print("OK: missing_hour_records (counter/day with <24 hrs) =", missing_hour_records)

    con.close()

if __name__ == "__main__":
    main()
