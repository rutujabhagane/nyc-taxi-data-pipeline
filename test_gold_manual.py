
import duckdb

from src.gold import build_daily_zone_metrics

con = duckdb.connect()

for month in ["2024-02", "2024-03"]:

    print(f"\nBuilding Gold metrics for {month}")

    output_path = build_daily_zone_metrics(con, month)

    # Read generated Gold data
    result = con.execute("""
        SELECT *
        FROM read_parquet(?)
        ORDER BY pickup_date, pickup_zone
        LIMIT 10
    """, [str(output_path)]).fetchdf()

    print("\nSample Gold records:")
    print(result.to_string(index=False))

    # Validate trip-count reconciliation
    silver_count = con.execute("""
        SELECT COUNT(*)
        FROM read_parquet(?)
    """, [
        f"data/silver/valid/valid_trips_{month}.parquet"
    ]).fetchone()[0]

    gold_count = con.execute("""
        SELECT SUM(total_trips)
        FROM read_parquet(?)
    """, [str(output_path)]).fetchone()[0]

    print(f"\nSilver valid trips: {silver_count:,}")
    print(f"Gold aggregated trips: {gold_count:,}")

    assert silver_count == gold_count, (
        f"Trip count mismatch for {month}"
    )

    print("PASS: Gold trip counts reconcile with Silver.")

con.close()
