import argparse
import sys
import duckdb

from src.ingestion import ingest_sources
from src.silver import build_silver
from src.quality_checks import run_all_quality_checks
from src.gold import (
    prepare_hourly_weather,
    build_daily_zone_metrics,
    build_hourly_trips_weather,
)


def run_pipeline(month: str) -> None:
    print("\n" + "=" * 60)
    print(f"STARTING NYC TAXI PIPELINE FOR {month}")
    print("=" * 60)

    # Step 1: Download source data into Bronze
    print("\nSTEP 1: BRONZE INGESTION")
    ingest_sources()

    # Step 2: Validate and transform Bronze data into Silver
    print("\nSTEP 2: SILVER PROCESSING")
    build_silver(month)

    # Step 3: Run critical quality checks before updating Gold
    print("\nSTEP 3: QUALITY CHECKS")
    con = duckdb.connect()

    try:
        run_all_quality_checks(con, month)

        print("\nAll quality checks passed.")

        # Step 4: Build Gold tables only after checks pass
        print("\nSTEP 4: GOLD PROCESSING")

        prepare_hourly_weather(con)

        build_daily_zone_metrics(con, month)

        build_hourly_trips_weather(con, month)

    finally:
        con.close()

    print("\n" + "=" * 60)
    print(f"PIPELINE COMPLETED SUCCESSFULLY FOR {month}")
    print("=" * 60)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="NYC Yellow Taxi Data Pipeline"
    )

    parser.add_argument(
        "--month",
        required=True,
        choices=["2024-02", "2024-03"],
        help="Month to process (2024-02 or 2024-03)",
    )

    args = parser.parse_args()

    try:
        run_pipeline(args.month)

    except Exception as exc:
        print("\n" + "!" * 60)
        print("PIPELINE FAILED")
        print(f"Month: {args.month}")
        print(f"Error: {exc}")
        print("!" * 60)
        sys.exit(1)
