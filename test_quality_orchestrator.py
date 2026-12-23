
import duckdb
from unittest.mock import patch

import src.quality_checks as qc

con = duckdb.connect()

# Scenario 1: All checks pass
print("\n========== SUCCESS SCENARIO ==========")

qc.run_all_quality_checks(con, "2024-02")


# Scenario 2: Simulate a quality-check failure
print("\n========== FAILURE SCENARIO ==========")

try:
    with patch.object(
        qc,
        "check_valid_trip_integrity",
        side_effect=ValueError(
            "VALID_TRIP_INTEGRITY FAILED: "
            "1 invalid record found."
        )
    ):
        qc.run_all_quality_checks(con, "2024-02")

except RuntimeError as exc:
    print("\nExpected critical failure:")
    print(exc)

con.close()
