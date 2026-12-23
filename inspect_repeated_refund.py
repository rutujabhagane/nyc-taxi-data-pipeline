import duckdb

con = duckdb.connect()

path = "data/bronze/yellow_taxi_2024-02.parquet"

query = """
WITH signatures AS (
    SELECT
        tpep_pickup_datetime,
        tpep_dropoff_datetime,
        PULocationID,
        DOLocationID,
        trip_distance,
        ABS(fare_amount) AS fare_amount,
        ABS(total_amount) AS total_amount,
        COUNT(*) FILTER (WHERE total_amount > 0) AS positive_count,
        COUNT(*) FILTER (WHERE total_amount < 0) AS negative_count
    FROM read_parquet(?)
    WHERE total_amount <> 0
    GROUP BY ALL
)
SELECT *
FROM signatures
WHERE positive_count > 1 OR negative_count > 1
"""

df = con.execute(query, [path]).fetchdf()
print(df.to_string(index=False))

con.close()