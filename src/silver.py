
from pathlib import Path

import duckdb

from src.refunds import flag_refund_records
from src.validation import build_validation_query


def build_silver(month):
    """
    Build Silver valid and quarantine datasets for a month.
    """

    parquet_path = (
        f"data/bronze/yellow_taxi_{month}.parquet"
    )

    valid_dir = Path("data/silver/valid")
    quarantine_dir = Path("data/silver/quarantine")

    valid_dir.mkdir(parents=True, exist_ok=True)
    quarantine_dir.mkdir(parents=True, exist_ok=True)

    valid_path = valid_dir / f"valid_trips_{month}.parquet"
    quarantine_path = (
        quarantine_dir / f"quarantine_trips_{month}.parquet"
    )

    con = duckdb.connect()

    try:
        # 1. Load source records
        con.execute("""
            CREATE OR REPLACE TEMP TABLE raw_trips AS
            SELECT *
            FROM read_parquet(?)
        """, [parquet_path])

        # 2. Identify potential refund records
        refund_count = flag_refund_records(
            con,
            parquet_path
        )

        # 3. Classify all records
        validation_query = build_validation_query(month)

        con.execute(f"""
            CREATE OR REPLACE TEMP TABLE classified_trips AS
            {validation_query}
        """)

        # 4. Write valid records
        con.execute("""
            COPY (
                SELECT *
                FROM classified_trips
                WHERE record_status = 'VALID'
            )
            TO ?
            (FORMAT PARQUET)
        """, [str(valid_path)])

        # 5. Write quarantined records
        con.execute("""
            COPY (
                SELECT *
                FROM classified_trips
                WHERE record_status = 'QUARANTINED'
            )
            TO ?
            (FORMAT PARQUET)
        """, [str(quarantine_path)])

        # 6. Print summary
        summary = con.execute("""
            SELECT
                record_status,
                COUNT(*) AS record_count
            FROM classified_trips
            GROUP BY record_status
        """).fetchdf()

        print(f"\nSilver processing completed: {month}")
        print(f"Potential refund records: {refund_count:,}")
        print(summary.to_string(index=False))
        print(f"Valid output: {valid_path}")
        print(f"Quarantine output: {quarantine_path}")

    finally:
        con.close()
