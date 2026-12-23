
import duckdb

FILES = {
    "2024-02": "data/bronze/yellow_taxi_2024-02.parquet",
    "2024-03": "data/bronze/yellow_taxi_2024-03.parquet"
}

con = duckdb.connect()

for month, path in FILES.items():

    print("\n" + "=" * 65)
    print(f"REFUND INVESTIGATION: {month}")
    print("=" * 65)

    con.execute(f"""
        CREATE OR REPLACE VIEW taxi AS
        SELECT * FROM read_parquet('{path}')
    """)

    # Group potential original and reversal records
    query = """
        WITH classified AS (
            SELECT
                tpep_pickup_datetime,
                tpep_dropoff_datetime,
                PULocationID,
                DOLocationID,
                ROUND(trip_distance, 3) AS trip_distance,
                ROUND(ABS(fare_amount), 2) AS fare_amount,
                ROUND(ABS(total_amount), 2) AS total_amount,

                CASE
                    WHEN total_amount > 0 THEN 'POSITIVE'
                    WHEN total_amount < 0 THEN 'NEGATIVE'
                END AS transaction_type

            FROM taxi
            WHERE total_amount <> 0
        ),

        grouped AS (
            SELECT
                tpep_pickup_datetime,
                tpep_dropoff_datetime,
                PULocationID,
                DOLocationID,
                trip_distance,
                fare_amount,
                total_amount,

                COUNT(*) FILTER (
                    WHERE transaction_type = 'POSITIVE'
                ) AS positive_count,

                COUNT(*) FILTER (
                    WHERE transaction_type = 'NEGATIVE'
                ) AS negative_count

            FROM classified

            GROUP BY ALL
        )

        SELECT
            SUM(positive_count) AS positive_records,
            SUM(negative_count) AS negative_records,

            SUM(LEAST(positive_count, negative_count))
                AS potential_refund_pairs,

            SUM(
                negative_count -
                LEAST(positive_count, negative_count)
            ) AS unmatched_negative_records,

            SUM(
                positive_count -
                LEAST(positive_count, negative_count)
            ) AS unmatched_positive_records

        FROM grouped
    """

    print("\n1. MATCHING SUMMARY")

    print(
        con.execute(query).df().to_string(index=False)
    )

    # Inspect matched transaction groups
    sample_query = """
        SELECT
            tpep_pickup_datetime,
            tpep_dropoff_datetime,
            PULocationID,
            DOLocationID,
            trip_distance,
            fare_amount,
            total_amount,
            positive_count,
            negative_count

        FROM (
            SELECT
                tpep_pickup_datetime,
                tpep_dropoff_datetime,
                PULocationID,
                DOLocationID,
                ROUND(trip_distance, 3) AS trip_distance,
                ROUND(ABS(fare_amount), 2) AS fare_amount,
                ROUND(ABS(total_amount), 2) AS total_amount,

                COUNT(*) FILTER (
                    WHERE total_amount > 0
                ) AS positive_count,

                COUNT(*) FILTER (
                    WHERE total_amount < 0
                ) AS negative_count

            FROM taxi
            WHERE total_amount <> 0
            GROUP BY ALL
        )

        WHERE positive_count > 0
          AND negative_count > 0

        LIMIT 10
    """

    print("\n2. SAMPLE MATCHED TRANSACTION GROUPS")

    print(
        con.execute(sample_query).df().to_string(index=False)
    )

con.close()
