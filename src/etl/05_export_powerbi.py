import duckdb
from src.config import DUCKDB_PATH, EXPORTS

EXPORT_TARGETS = [
    "vw_uplift_dec_2024_vs_2023",
    "vw_festive_kpis",
    "vw_christmas_week_compare",
    "vw_data_health",
    # Optional but great for heatmaps (can be large)
    "vw_december_hourly",
]

def main():
    EXPORTS.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DUCKDB_PATH))

    for v in EXPORT_TARGETS:
        parquet_path = EXPORTS / f"{v}.parquet"
        csv_path = EXPORTS / f"{v}.csv"

        # Parquet export
        con.execute(f"COPY (SELECT * FROM {v}) TO '{parquet_path.as_posix()}' (FORMAT PARQUET)")
        # CSV export (handy fallback)
        con.execute(f"COPY (SELECT * FROM {v}) TO '{csv_path.as_posix()}' (HEADER, DELIMITER ',')")

        print(f"OK: exported {v} ->")
        print(f"    {parquet_path}")
        print(f"    {csv_path}")

    con.close()

if __name__ == "__main__":
    main()
