def prepare_hourly_weather(con):
    """
    Load UTC weather timestamps and convert them to
    America/New_York local time.
    """

    weather_path = "data/bronze/hourly_weather.json"

    con.execute("""
        CREATE OR REPLACE TEMP TABLE hourly_weather AS
        SELECT
            timezone(
                'America/New_York',
                CAST(time AS TIMESTAMP) AT TIME ZONE 'UTC'
            ) AS weather_hour,
            precipitation,
            temperature_2m
        FROM (
            SELECT
                UNNEST(hourly.time) AS time,
                UNNEST(hourly.precipitation) AS precipitation,
                UNNEST(hourly.temperature_2m) AS temperature_2m
            FROM read_json_auto(?)
        )
    """, [weather_path])

    print("Hourly weather prepared in New York local time.")

def build_hourly_trips_weather(con, month):
    """
    Aggregate valid taxi trips by New York local hour
    and attach hourly weather data.
    """
    from datetime import datetime
    from pathlib import Path

    silver_path = f"data/silver/valid/valid_trips_{month}.parquet"

    start_date = datetime.strptime(month, "%Y-%m").date()

    if start_date.month == 12:
        next_month = start_date.replace(
            year=start_date.year + 1, month=1
        )
    else:
        next_month = start_date.replace(
            month=start_date.month + 1
        )

    output_dir = Path("data/gold")
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / f"hourly_trips_weather_{month}.parquet"

    con.execute("""
        CREATE OR REPLACE TEMP TABLE hourly_taxi_trips AS
        SELECT
            DATE_TRUNC('hour', tpep_pickup_datetime) AS pickup_hour,
            COUNT(*) AS total_trips
        FROM read_parquet(?)
        GROUP BY 1
    """, [silver_path])

    con.execute("""
        COPY (
            SELECT
                w.weather_hour,
                COALESCE(t.total_trips, 0) AS total_trips,
                w.precipitation,
                w.temperature_2m
            FROM hourly_weather w
            LEFT JOIN hourly_taxi_trips t
                ON w.weather_hour = t.pickup_hour
            WHERE w.weather_hour >= CAST(? AS TIMESTAMP)
              AND w.weather_hour < CAST(? AS TIMESTAMP)
            ORDER BY w.weather_hour
        )
        TO ?
        (FORMAT PARQUET)
    """, [
        str(start_date),
        str(next_month),
        str(output_path)
    ])

    print(f"Hourly trips + weather generated for {month}: {output_path}")

    return output_path


def build_daily_zone_metrics(con, month):
    """
    Aggregate daily trip counts and revenue by pickup zone.
    """
    from pathlib import Path

    silver_path = f"data/silver/valid/valid_trips_{month}.parquet"

    output_dir = Path("data/gold")
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / f"daily_zone_metrics_{month}.parquet"

    con.execute("""
        COPY (
            SELECT
                CAST(tpep_pickup_datetime AS DATE) AS pickup_date,
                PULocationID AS pickup_zone,
                COUNT(*) AS total_trips,
                CAST(
                SUM(CAST(total_amount AS DECIMAL(18, 2)))
                 AS DECIMAL(18, 2)
                    ) AS total_revenue
            FROM read_parquet(?)
            GROUP BY
                CAST(tpep_pickup_datetime AS DATE),
                PULocationID
            ORDER BY
                pickup_date,
                pickup_zone
        ) TO ? (FORMAT PARQUET)
    """, [silver_path, str(output_path)])

    print(f"Daily zone metrics generated for {month}: {output_path}")

    return output_path