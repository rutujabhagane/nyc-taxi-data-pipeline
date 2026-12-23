
def flag_refund_records(con, parquet_path):
    """
    Identify potential original/refund transaction pairs.

    Returns the number of source records flagged as potential
    refund originals or reversals.
    """

    # Load the source data into a temporary table.
    con.execute(
        """
        CREATE OR REPLACE TEMP TABLE raw_trips AS
        SELECT *
        FROM read_parquet(?)
        """,
        [parquet_path]
    )

    # Find signatures containing both positive and negative records.
    con.execute("""
        CREATE OR REPLACE TEMP TABLE refund_signatures AS
        SELECT
            tpep_pickup_datetime,
            tpep_dropoff_datetime,
            PULocationID,
            DOLocationID,
            trip_distance,
            ABS(fare_amount) AS abs_fare,
            ABS(total_amount) AS abs_total

        FROM raw_trips

        WHERE total_amount IS NOT NULL
          AND total_amount <> 0
          AND fare_amount IS NOT NULL
          AND trip_distance IS NOT NULL
          AND tpep_pickup_datetime IS NOT NULL
          AND tpep_dropoff_datetime IS NOT NULL
          AND PULocationID IS NOT NULL
          AND DOLocationID IS NOT NULL

        GROUP BY
            tpep_pickup_datetime,
            tpep_dropoff_datetime,
            PULocationID,
            DOLocationID,
            trip_distance,
            ABS(fare_amount),
            ABS(total_amount)

        HAVING
            COUNT(*) FILTER (
                WHERE total_amount > 0
            ) > 0

            AND

            COUNT(*) FILTER (
                WHERE total_amount < 0
            ) > 0
    """)

    # Match the signatures back to the original source records.
    con.execute("""
        CREATE OR REPLACE TEMP TABLE refund_flagged_trips AS
        SELECT
            r.*,

            CASE
                WHEN r.total_amount > 0
                    THEN 'POTENTIAL_REFUND_ORIGINAL'
                WHEN r.total_amount < 0
                    THEN 'POTENTIAL_REFUND_REVERSAL'
            END AS refund_reason

        FROM raw_trips r

        INNER JOIN refund_signatures s
            ON r.tpep_pickup_datetime
                IS NOT DISTINCT FROM s.tpep_pickup_datetime

           AND r.tpep_dropoff_datetime
                IS NOT DISTINCT FROM s.tpep_dropoff_datetime

           AND r.PULocationID
                IS NOT DISTINCT FROM s.PULocationID

           AND r.DOLocationID
                IS NOT DISTINCT FROM s.DOLocationID

           AND r.trip_distance
                IS NOT DISTINCT FROM s.trip_distance

           AND ABS(r.fare_amount)
                IS NOT DISTINCT FROM s.abs_fare

           AND ABS(r.total_amount)
                IS NOT DISTINCT FROM s.abs_total
    """)

    count = con.execute("""
        SELECT COUNT(*)
        FROM refund_flagged_trips
    """).fetchone()[0]

    return count
