
import duckdb

from src.refunds import flag_refund_records

con = duckdb.connect()

for month in ["2024-02", "2024-03"]:

    parquet_path = (
        f"data/bronze/yellow_taxi_{month}.parquet"
    )

    count = flag_refund_records(con, parquet_path)

    print(f"\nRefund investigation: {month}")
    print(f"Potential refund records flagged: {count}")

    print(
        con.execute("""
            SELECT
                refund_reason,
                COUNT(*) AS record_count
            FROM refund_flagged_trips
            GROUP BY refund_reason
            ORDER BY refund_reason
        """).fetchdf().to_string(index=False)
    )
