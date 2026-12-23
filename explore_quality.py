
import duckdb

FILES = {
    "2024-02": "data/bronze/yellow_taxi_2024-02.parquet",
    "2024-03": "data/bronze/yellow_taxi_2024-03.parquet"
}

con = duckdb.connect()


def explore_month(month, file_path):

    print("\n" + "=" * 70)
    print(f"DATA QUALITY PROFILING: {month}")
    print("=" * 70)

    con.execute(
        f"CREATE OR REPLACE VIEW taxi AS "
        f"SELECT * FROM read_parquet('{file_path}')"
    )

    # 1. Null value analysis
    print("\n1. NULL VALUE ANALYSIS")

    null_query = """
        SELECT
            COUNT(*) AS total_rows,
            COUNT(*) FILTER (
                WHERE tpep_pickup_datetime IS NULL
            ) AS null_pickup,
            COUNT(*) FILTER (
                WHERE tpep_dropoff_datetime IS NULL
            ) AS null_dropoff,
            COUNT(*) FILTER (
                WHERE total_amount IS NULL
            ) AS null_total_amount,
            COUNT(*) FILTER (
                WHERE fare_amount IS NULL
            ) AS null_fare,
            COUNT(*) FILTER (
                WHERE trip_distance IS NULL
            ) AS null_distance
        FROM taxi
    """

    print(con.execute(null_query).df().to_string(index=False))

    # 2. Duplicate analysis
    print("\n2. EXACT DUPLICATE ANALYSIS")

    duplicate_query = """
        SELECT COALESCE(SUM(row_count - 1), 0) AS duplicate_rows
        FROM (
            SELECT *, COUNT(*) AS row_count
            FROM taxi
            GROUP BY ALL
        )
    """

    print(con.execute(duplicate_query).df().to_string(index=False))

    # 3. Business-rule violations
    print("\n3. BUSINESS RULE VIOLATIONS")

    quality_query = """
        SELECT
            COUNT(*) FILTER (
                WHERE tpep_pickup_datetime IS NOT NULL
                  AND (
                    tpep_pickup_datetime < ?
                    OR tpep_pickup_datetime >= ?
                  )
            ) AS outside_month,

            COUNT(*) FILTER (
                WHERE tpep_pickup_datetime IS NOT NULL
                  AND tpep_dropoff_datetime IS NOT NULL
                  AND tpep_dropoff_datetime <= tpep_pickup_datetime
            ) AS invalid_timestamp,

            COUNT(*) FILTER (
                WHERE tpep_pickup_datetime IS NOT NULL
                  AND tpep_dropoff_datetime IS NOT NULL
                  AND date_diff(
                    'second',
                    tpep_pickup_datetime,
                    tpep_dropoff_datetime
                  ) > 21600
            ) AS duration_over_6_hours,

            COUNT(*) FILTER (
                WHERE trip_distance <= 0
            ) AS invalid_distance,

            COUNT(*) FILTER (
                WHERE trip_distance > 100
            ) AS distance_over_100,

            COUNT(*) FILTER (
                WHERE total_amount <= 0
            ) AS invalid_total_amount,

            COUNT(*) FILTER (
                WHERE fare_amount < 0
            ) AS negative_fare

        FROM taxi
    """

    start_date = month + "-01"
    end_date = (
        "2024-03-01" if month == "2024-02"
        else "2024-04-01"
    )

    result = con.execute(
        quality_query,
        [start_date, end_date]
    )

    print(result.df().to_string(index=False))

    # 4. Inspect negative transactions
    print("\n4. NEGATIVE TRANSACTION SAMPLE")

    negative_query = """
        SELECT
            tpep_pickup_datetime,
            tpep_dropoff_datetime,
            PULocationID,
            DOLocationID,
            fare_amount,
            total_amount,
            payment_type
        FROM taxi
        WHERE total_amount < 0 OR fare_amount < 0
        LIMIT 10
    """

    print(
        con.execute(negative_query).df().to_string(index=False)
    )

    # 5. Inspect unusual durations
    print("\n5. LONG DURATION SAMPLE")

    duration_query = """
        SELECT
            tpep_pickup_datetime,
            tpep_dropoff_datetime,
            trip_distance,
            date_diff(
                'minute',
                tpep_pickup_datetime,
                tpep_dropoff_datetime
            ) AS duration_minutes
        FROM taxi
        WHERE tpep_dropoff_datetime > tpep_pickup_datetime
          AND date_diff(
                'second',
                tpep_pickup_datetime,
                tpep_dropoff_datetime
              ) > 21600
        LIMIT 10
    """

    print(
        con.execute(duration_query).df().to_string(index=False)
    )


for month, path in FILES.items():
    explore_month(month, path)

con.close()
