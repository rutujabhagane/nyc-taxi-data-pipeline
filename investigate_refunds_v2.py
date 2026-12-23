
import duckdb

FILES = {
    "2024-02": "data/bronze/yellow_taxi_2024-02.parquet",
    "2024-03": "data/bronze/yellow_taxi_2024-03.parquet"
}

con = duckdb.connect()

for month, path in FILES.items():

    print("\n" + "=" * 65)
    print(f"EXACT REFUND MATCHING: {month}")
    print("=" * 65)

    con.execute(f"""
        CREATE OR REPLACE VIEW taxi AS
        SELECT * FROM read_parquet('{path}')
    """)

    query = """
        WITH grouped AS (
            SELECT
                tpep_pickup_datetime,
                tpep_dropoff_datetime,
                PULocationID,
                DOLocationID,
                trip_distance,
                ABS(fare_amount) AS fare_amount,
                ABS(total_amount) AS total_amount,

                COUNT(*) FILTER (
                    WHERE total_amount > 0
                ) AS positive_count,

                COUNT(*) FILTER (
                    WHERE total_amount < 0
                ) AS negative_count,

                STRING_AGG(
                    DISTINCT CAST(payment_type AS VARCHAR), ','
                ) AS payment_types

            FROM taxi
            WHERE total_amount <> 0
              AND fare_amount IS NOT NULL
              AND trip_distance IS NOT NULL

            GROUP BY ALL
        )

        SELECT
            SUM(positive_count) AS positive_records,
            SUM(negative_count) AS negative_records,

            SUM(LEAST(positive_count, negative_count))
                AS potential_pairs,

            SUM(
                negative_count -
                LEAST(positive_count, negative_count)
            ) AS unmatched_negative,

            SUM(
                positive_count -
                LEAST(positive_count, negative_count)
            ) AS unmatched_positive

        FROM grouped
    """

    print("\nMATCHING SUMMARY")

    print(
        con.execute(query).df().to_string(index=False)
    )

    sample_query = """
        WITH grouped AS (
            SELECT
                tpep_pickup_datetime,
                tpep_dropoff_datetime,
                PULocationID,
                DOLocationID,
                trip_distance,
                ABS(fare_amount) AS fare_amount,
                ABS(total_amount) AS total_amount,

                COUNT(*) FILTER (
                    WHERE total_amount > 0
                ) AS positive_count,

                COUNT(*) FILTER (
                    WHERE total_amount < 0
                ) AS negative_count,

                STRING_AGG(
                    DISTINCT CAST(payment_type AS VARCHAR), ','
                ) AS payment_types

            FROM taxi
            WHERE total_amount <> 0
            GROUP BY ALL
        )

        SELECT *
        FROM grouped
        WHERE positive_count > 0
          AND negative_count > 0
        ORDER BY tpep_pickup_datetime
        LIMIT 15
    """

    print("\nMATCHED TRANSACTION SAMPLES")

    print(
        con.execute(sample_query).df().to_string(index=False)
    )

con.close()
