
import duckdb

files = [
    "data/bronze/yellow_taxi_2024-02.parquet",
    "data/bronze/yellow_taxi_2024-03.parquet"
]

for file in files:
    print(f"\n{'=' * 60}")
    print(f"FILE: {file}")
    print(f"{'=' * 60}")

    result = duckdb.sql(f"""
        SELECT
            COUNT(*) AS total_records,
            MIN(tpep_pickup_datetime) AS first_pickup,
            MAX(tpep_pickup_datetime) AS last_pickup
        FROM read_parquet('{file}')
    """)

    print(result)

    print("\nColumn information:")

    schema = duckdb.sql(f"""
        DESCRIBE SELECT *
        FROM read_parquet('{file}')
    """)

    print(schema)
