
def build_validation_query(month):
    """
    Build SQL to classify raw taxi records
    according to the assignment's business rules.

    Returns one row per source record, with:
    - quarantine_reasons: all applicable rejection reasons
    - record_status: VALID or QUARANTINED
    """

    return f"""
    WITH classified AS (
        SELECT
            r.*,

            ARRAY_CONCAT(
                -- 1. Missing pickup timestamp
                CASE
                    WHEN r.tpep_pickup_datetime IS NULL
                    THEN ['NULL_PICKUP']
                    ELSE []
                END,

                -- 2. Missing dropoff timestamp
                CASE
                    WHEN r.tpep_dropoff_datetime IS NULL
                    THEN ['NULL_DROPOFF']
                    ELSE []
                END,

                -- 3. Dropoff must be after pickup
                CASE
                    WHEN r.tpep_pickup_datetime IS NOT NULL
                     AND r.tpep_dropoff_datetime IS NOT NULL
                     AND r.tpep_dropoff_datetime <= r.tpep_pickup_datetime
                    THEN ['INVALID_TIMESTAMP']
                    ELSE []
                END,

                -- 4. Trip duration must not exceed 6 hours
                CASE
                    WHEN r.tpep_pickup_datetime IS NOT NULL
                     AND r.tpep_dropoff_datetime IS NOT NULL
                     AND r.tpep_dropoff_datetime > r.tpep_pickup_datetime
                     AND DATE_DIFF(
                         'second',
                         r.tpep_pickup_datetime,
                         r.tpep_dropoff_datetime
                     ) > 21600
                    THEN ['DURATION_EXCEEDED']
                    ELSE []
                END,

                -- 5. Distance must be greater than zero
                CASE
                    WHEN r.trip_distance IS NULL
                      OR r.trip_distance <= 0
                    THEN ['INVALID_DISTANCE']
                    ELSE []
                END,

                -- 6. Distance must not exceed 100 miles
                CASE
                    WHEN r.trip_distance > 100
                    THEN ['DISTANCE_EXCEEDED']
                    ELSE []
                END,

                -- 7. Total amount must be positive
                CASE
                    WHEN r.total_amount IS NULL
                      OR r.total_amount <= 0
                    THEN ['INVALID_TOTAL_AMOUNT']
                    ELSE []
                END,

                -- 8. Fare amount must be non-negative
                CASE
                    WHEN r.fare_amount IS NULL
                      OR r.fare_amount < 0
                    THEN ['NEGATIVE_FARE']
                    ELSE []
                END,

                -- 9. Pickup must belong to requested month
                CASE
                    WHEN r.tpep_pickup_datetime IS NOT NULL
                     AND STRFTIME(
                         r.tpep_pickup_datetime,
                         '%Y-%m'
                     ) <> '{month}'
                    THEN ['OUTSIDE_REQUESTED_MONTH']
                    ELSE []
                END,

                -- 10. Exclude potential refund originals and reversals
                CASE
                    WHEN EXISTS (
                        SELECT 1
                        FROM refund_flagged_trips f
                        WHERE r.tpep_pickup_datetime
                                IS NOT DISTINCT FROM f.tpep_pickup_datetime
                          AND r.tpep_dropoff_datetime
                                IS NOT DISTINCT FROM f.tpep_dropoff_datetime
                          AND r.PULocationID
                                IS NOT DISTINCT FROM f.PULocationID
                          AND r.DOLocationID
                                IS NOT DISTINCT FROM f.DOLocationID
                          AND r.trip_distance
                                IS NOT DISTINCT FROM f.trip_distance
                          AND ABS(r.fare_amount)
                                IS NOT DISTINCT FROM ABS(f.fare_amount)
                          AND ABS(r.total_amount)
                                IS NOT DISTINCT FROM ABS(f.total_amount)
                    )
                    THEN ['POTENTIAL_REFUND']
                    ELSE []
                END
            ) AS quarantine_reasons

        FROM raw_trips r
    )

    SELECT
        *,
        CASE
            WHEN ARRAY_LENGTH(quarantine_reasons) = 0
            THEN 'VALID'
            ELSE 'QUARANTINED'
        END AS record_status

    FROM classified
    """
