
import duckdb


def check_valid_trip_integrity(con, month):
    """
    Verify that Silver valid data contains no records
    violating the assignment's business rules.
    """

    valid_path = (
        f"data/silver/valid/valid_trips_{month}.parquet"
    )

    query = """
        SELECT COUNT(*)
        FROM read_parquet(?)
        WHERE
            tpep_pickup_datetime IS NULL

            OR tpep_dropoff_datetime IS NULL

            OR tpep_dropoff_datetime <= tpep_pickup_datetime

            OR DATE_DIFF(
                'second',
                tpep_pickup_datetime,
                tpep_dropoff_datetime
            ) > 21600

            OR trip_distance IS NULL
            OR trip_distance <= 0
            OR trip_distance > 100

            OR total_amount IS NULL
            OR total_amount <= 0

            OR fare_amount IS NULL
            OR fare_amount < 0

            OR STRFTIME(
                tpep_pickup_datetime,
                '%Y-%m'
            ) <> ?
    """

    invalid_count = con.execute(
        query,
        [valid_path, month]
    ).fetchone()[0]

    if invalid_count > 0:
        raise ValueError(
            f"VALID_TRIP_INTEGRITY FAILED for {month}: "
            f"{invalid_count:,} invalid records found "
            f"in Silver valid dataset."
        )

    print(
        f"PASS: Valid-trip integrity for {month} "
        f"(Invalid records=0)"
    )

    return True

def check_row_count_reconciliation(con, month):
    """
    Verify that every Bronze record is present
    in either the Silver valid or quarantine dataset.
    """

    bronze_path = (
        f"data/bronze/yellow_taxi_{month}.parquet"
    )

    valid_path = (
        f"data/silver/valid/valid_trips_{month}.parquet"
    )

    quarantine_path = (
        f"data/silver/quarantine/quarantine_trips_{month}.parquet"
    )

    bronze_count = con.execute("""
        SELECT COUNT(*)
        FROM read_parquet(?)
    """, [bronze_path]).fetchone()[0]

    valid_count = con.execute("""
        SELECT COUNT(*)
        FROM read_parquet(?)
    """, [valid_path]).fetchone()[0]

    quarantine_count = con.execute("""
        SELECT COUNT(*)
        FROM read_parquet(?)
    """, [quarantine_path]).fetchone()[0]

    silver_count = valid_count + quarantine_count

    if bronze_count != silver_count:
        raise ValueError(
            f"ROW_COUNT_RECONCILIATION FAILED for {month}: "
            f"Bronze={bronze_count:,}, "
            f"Silver={silver_count:,}, "
            f"Difference={bronze_count - silver_count:,}"
        )

    print(
        f"PASS: Row-count reconciliation for {month} "
        f"(Bronze={bronze_count:,}, Silver={silver_count:,})"
    )

    return True


def check_quarantine_integrity(con, month):
    """
    Verify that every quarantined record has at least
    one quarantine reason and the correct status.
    """

    quarantine_path = (
        f"data/silver/quarantine/quarantine_trips_{month}.parquet"
    )

    invalid_count = con.execute("""
        SELECT COUNT(*)
        FROM read_parquet(?)
        WHERE
            record_status <> 'QUARANTINED'
            OR quarantine_reasons IS NULL
            OR ARRAY_LENGTH(quarantine_reasons) = 0
    """, [quarantine_path]).fetchone()[0]

    if invalid_count > 0:
        raise ValueError(
            f"QUARANTINE_INTEGRITY FAILED for {month}: "
            f"{invalid_count:,} invalid quarantine records found."
        )

    print(
        f"PASS: Quarantine integrity for {month} "
        f"(Invalid records=0)"
    )

    return True


def run_all_quality_checks(con, month):
    """
    Run all critical quality checks.
    Stop processing if any check fails.
    """

    print(f"\nRunning quality checks for {month}")

    checks = [
        check_row_count_reconciliation,
        check_valid_trip_integrity,
        check_quarantine_integrity,
    ]

    try:
        for check in checks:
            check(con, month)

    except Exception as exc:
        raise RuntimeError(
            f"CRITICAL QUALITY CHECK FAILURE for {month}. "
            f"Gold processing must not continue. "
            f"Details: {exc}"
        ) from exc

    print(f"\nAll quality checks passed for {month}.")

    return True
