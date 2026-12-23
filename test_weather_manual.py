import duckdb
from src.gold import (
    prepare_hourly_weather,
    build_hourly_trips_weather
)

con = duckdb.connect()

prepare_hourly_weather(con)

for month in ["2024-02", "2024-03"]:
    print(f"\nBuilding hourly Gold metrics for {month}")

    output_path = build_hourly_trips_weather(con, month)

    result = con.execute("""
        SELECT *
        FROM read_parquet(?)
        ORDER BY weather_hour
        LIMIT 5
    """, [str(output_path)]).fetchdf()

    print(result.to_string(index=False))

    summary = con.execute("""
        SELECT
            COUNT(*) AS total_hours,
            SUM(total_trips) AS total_trips,
            SUM(CASE WHEN precipitation >= 1 THEN 1 ELSE 0 END)
                AS rainy_hours,
            SUM(CASE WHEN precipitation = 0 THEN 1 ELSE 0 END)
                AS dry_hours
        FROM read_parquet(?)
    """, [str(output_path)]).fetchdf()

    print("\nSummary:")
    print(summary.to_string(index=False))

    assert summary.iloc[0]["total_hours"] == (
        696 if month == "2024-02" else 743
    )

con.close()