import duckdb

FILES = {
    "2024-02": "data/bronze/yellow_taxi_2024-02.parquet",
    "2024-03": "data/bronze/yellow_taxi_2024-03.parquet",
}

con = duckdb.connect()

for month, path in FILES.items():
    print(f"\n{'=' * 55}")
    print(f"REFUND MATCH AMBIGUITY: {month}")
    print("=" * 55)

    con.execute(f"""
        CREATE OR REPLACE VIEW taxi AS
        SELECT * FROM read_parquet('{path}')
    """)

    result = con.execute("""
        WITH signatures AS (
            SELECT
                tpep_pickup_datetime,
                tpep_dropoff_datetime,
                PULocationID,
                DOLocationID,
                trip_distance,
                ABS(fare_amount) AS fare_amount,
                ABS(total_amount) AS total_amount,
                COUNT(*) FILTER (WHERE total_amount > 0) AS positive_count,
                COUNT(*) FILTER (WHERE total_amount < 0) AS negative_count
            FROM taxi
            WHERE total_amount <> 0
            GROUP BY ALL
        )
        SELECT
            COUNT(*) FILTER (
                WHERE positive_count > 0 AND negative_count > 0
            ) AS matched_signatures,

            COUNT(*) FILTER (
                WHERE positive_count > 1 OR negative_count > 1
            ) AS repeated_signatures,

            COUNT(*) FILTER (
                WHERE positive_count > 0
                  AND negative_count > 0
                  AND positive_count <> negative_count
            ) AS unequal_count_signatures,

            SUM(LEAST(positive_count, negative_count))
                AS pairable_records
        FROM signatures
    """).fetchone()

    print("Matched signatures:", result[0])
    print("Repeated signatures:", result[1])
    print("Unequal-count signatures:", result[2])
    print("Pairable records:", result[3])

con.close()