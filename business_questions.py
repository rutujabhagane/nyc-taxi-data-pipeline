# Business Questions – NYC Yellow Taxi Pipeline

import duckdb

con = duckdb.connect()

# --------------------------------------------------
# Q1. Monthly valid trips and total revenue
# --------------------------------------------------

print("\n" + "=" * 65)
print("Q1. MONTHLY VALID TRIPS AND REVENUE")
print("=" * 65)

for month in ["2024-02", "2024-03"]:
    path = f"data/silver/valid/valid_trips_{month}.parquet"

    result = con.execute("""
        SELECT
            COUNT(*) AS valid_trips,
            ROUND(SUM(total_amount), 2) AS total_revenue
        FROM read_parquet(?)
    """, [path]).fetchdf()

    print(f"\n{month}")
    print(result.to_string(index=False))


# --------------------------------------------------
# Q2. Top 5 pickup zones by valid trips in February
# --------------------------------------------------

print("\n" + "=" * 65)
print("Q2. TOP 5 PICKUP ZONES - FEBRUARY")
print("=" * 65)

result = con.execute("""
    SELECT
        g.pickup_zone,
        z.Zone,
        z.Borough,
        SUM(g.total_trips) AS total_trips
    FROM read_parquet(
        'data/gold/daily_zone_metrics_2024-02.parquet'
    ) g
    LEFT JOIN read_csv_auto(
        'data/bronze/taxi_zone_lookup.csv'
    ) z
        ON g.pickup_zone = z.LocationID
    GROUP BY
        g.pickup_zone,
        z.Zone,
        z.Borough
    ORDER BY total_trips DESC
    LIMIT 5
""").fetchdf()

print(result.to_string(index=False))


# --------------------------------------------------
# Q3. Trips and rainfall on March 23, 3 PM - 4 PM
# --------------------------------------------------

print("\n" + "=" * 65)
print("Q3. MARCH 23, 2024 - 3 PM TO 4 PM")
print("=" * 65)

result = con.execute("""
    SELECT
        weather_hour,
        total_trips,
        precipitation,
        temperature_2m
    FROM read_parquet(
        'data/gold/hourly_trips_weather_2024-03.parquet'
    )
    WHERE weather_hour = TIMESTAMP '2024-03-23 15:00:00'
""").fetchdf()

print(result.to_string(index=False))


# --------------------------------------------------
# Q4. Average trips per hour: rainy vs dry hours
# --------------------------------------------------

print("\n" + "=" * 65)
print("Q4. AVERAGE TRIPS PER HOUR - RAINY VS DRY")
print("=" * 65)

for month in ["2024-02", "2024-03"]:

    print(f"\n{month}")

    result = con.execute("""
        SELECT
            CASE
                WHEN precipitation >= 1 THEN 'Rainy'
                WHEN precipitation = 0 THEN 'Dry'
            END AS weather_type,
            COUNT(*) AS total_hours,
            ROUND(AVG(total_trips), 2) AS avg_trips_per_hour
        FROM read_parquet(?)
        WHERE precipitation >= 1
           OR precipitation = 0
        GROUP BY 1
        ORDER BY 1
    """, [
        f"data/gold/hourly_trips_weather_{month}.parquet"
    ]).fetchdf()

    print(result.to_string(index=False))


# --------------------------------------------------
# Q5. February quarantined records by reason
# --------------------------------------------------

print("\n" + "=" * 65)
print("Q5. FEBRUARY QUARANTINED RECORDS BY REASON")
print("=" * 65)

result = con.execute("""
    SELECT
        reason,
        COUNT(*) AS quarantined_records
    FROM read_parquet(
        'data/silver/quarantine/quarantine_trips_2024-02.parquet'
    ),
    UNNEST(quarantine_reasons) AS u(reason)
    GROUP BY reason
    ORDER BY quarantined_records DESC
""").fetchdf()

print(result.to_string(index=False))


con.close()