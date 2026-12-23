
from pathlib import Path
import requests

BRONZE_DIR = Path("data/bronze")

TAXI_URLS = {
    "2024-02": (
        "https://d37ci6vzurychx.cloudfront.net/trip-data/"
        "yellow_tripdata_2024-02.parquet"
    ),
    "2024-03": (
        "https://d37ci6vzurychx.cloudfront.net/trip-data/"
        "yellow_tripdata_2024-03.parquet"
    )
}

ZONE_URL = (
    "https://d37ci6vzurychx.cloudfront.net/misc/"
    "taxi_zone_lookup.csv"
)

WEATHER_URL = (
    "https://archive-api.open-meteo.com/v1/archive"
    "?latitude=40.7128&longitude=-74.0060"
    "&start_date=2024-02-01&end_date=2024-04-01"
    "&hourly=precipitation,temperature_2m"
    "&timezone=GMT"
)


def download_file(url: str, destination: Path) -> None:
    """Download a file safely into the Bronze layer."""

    if destination.exists() and destination.stat().st_size > 0:
        print(f"Already downloaded: {destination}")
        return

    destination.parent.mkdir(parents=True, exist_ok=True)
    temp_file = destination.with_suffix(destination.suffix + ".part")

    try:
        print(f"Downloading: {destination.name}")

        with requests.get(
            url,
            stream=True,
            timeout=(30, 300)
        ) as response:

            response.raise_for_status()

            with open(temp_file, "wb") as file:
                for chunk in response.iter_content(chunk_size=1024 * 1024):
                    if chunk:
                        file.write(chunk)

        temp_file.replace(destination)

        print(
            f"Downloaded successfully: {destination.name} "
            f"({destination.stat().st_size / (1024 * 1024):.2f} MB)"
        )

    except Exception:
        temp_file.unlink(missing_ok=True)
        raise


def ingest_sources() -> None:
    """Download all source datasets."""

    for month, url in TAXI_URLS.items():
        download_file(
            url,
            BRONZE_DIR / f"yellow_taxi_{month}.parquet"
        )

    download_file(
        ZONE_URL,
        BRONZE_DIR / "taxi_zone_lookup.csv"
    )

    download_file(
        WEATHER_URL,
        BRONZE_DIR / "hourly_weather.json"
    )

    print("\nBronze ingestion completed!")


if __name__ == "__main__":
    ingest_sources()
