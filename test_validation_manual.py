
import duckdb

from src.refunds import flag_refund_records
from src.validation import build_validation_query

month = "2024-02"

parquet_path = f"data/bronze/yellow_taxi_{month}.parquet"

con = duckdb.connect()

# 1. Load raw source records
con.execute("""
    CREATE OR REPLACE TEMP TABLE raw_trips AS
    SELECT *
    FROM read_parquet(?)
""", [parquet_path])

# 2. Identify potential refund records
refund_count = flag_refund_records(con, parquet_path)

print(f"Potential refund records: {refund_count:,}")

# 3. Execute validation
validation_query = build_validation_query(month)

con.execute(f"""
    CREATE OR REPLACE TEMP TABLE classified_trips AS
    {validation_query}
""")

# 4. Check valid vs quarantined counts
print("\nRecord classification:")

print(
    con.execute("""
        SELECT
            record_status,
            COUNT(*) AS record_count
        FROM classified_trips
        GROUP BY record_status
        ORDER BY record_status
    """).fetchdf().to_string(index=False)
)

# 5. Count each quarantine reason
print("\nQuarantine reasons:")

print(
    con.execute("""
        SELECT
            reason,
            COUNT(*) AS record_count
        FROM classified_trips,
        UNNEST(quarantine_reasons) AS t(reason)
        GROUP BY reason
        ORDER BY record_count DESC
    """).fetchdf().to_string(index=False)
)

# 6. Verify that no source records were lost or duplicated
source_count = con.execute("""
    SELECT COUNT(*) FROM raw_trips
""").fetchone()[0]

classified_count = con.execute("""
    SELECT COUNT(*) FROM classified_trips
""").fetchone()[0]

print("\nRow count verification:")
print(f"Source records:     {source_count:,}")
print(f"Classified records: {classified_count:,}")
print(f"Difference:         {source_count - classified_count:,}")
