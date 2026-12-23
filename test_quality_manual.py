
import duckdb

from src.quality_checks import (
    check_row_count_reconciliation,
    check_valid_trip_integrity,
    check_quarantine_integrity,
)

con = duckdb.connect()

for month in ["2024-02", "2024-03"]:
    print(f"\nChecking {month}")

    check_row_count_reconciliation(con, month)
    check_valid_trip_integrity(con, month)
    check_quarantine_integrity(con, month)

con.close()
