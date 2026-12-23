# CLAUDE.md

## Project Overview

This project is an end-to-end NYC Yellow Taxi data pipeline built using Python and DuckDB.

It processes February and March 2024 taxi trip data, combines hourly weather information, applies data-quality rules, and generates analytical Gold datasets.

## Architecture

The project follows a Bronze, Silver, and Gold architecture.

- **Bronze:** Raw taxi trip Parquet files, taxi zone lookup CSV, and hourly weather JSON.
- **Silver:** Validates taxi records, identifies potential refunds, and separates valid records from quarantined records.
- **Gold:** Produces daily pickup-zone metrics and hourly trip metrics enriched with weather data.

## Technology Stack

- Python
- DuckDB
- SQL
- Pandas
- PyArrow
- Requests

## Project Structure

- `pipeline.py`: Main pipeline entry point and orchestration.
- `src/ingestion.py`: Downloads source datasets.
- `src/refunds.py`: Identifies potential refund originals and reversals.
- `src/validation.py`: Applies business validation rules.
- `src/silver.py`: Builds valid and quarantined datasets.
- `src/quality_checks.py`: Runs critical data-quality checks.
- `src/gold.py`: Generates analytical datasets.
- `business_questions.py`: Answers the assignment's analytical questions.

## Business Rules

A valid trip must satisfy the following conditions:

1. Pickup and dropoff timestamps must not be NULL.
2. Dropoff must be after pickup.
3. Trip duration must not exceed 6 hours.
4. Trip distance must be greater than 0 and no more than 100 miles.
5. Total amount must be greater than 0.
6. Fare amount must not be negative.
7. Pickup timestamp must belong to the requested month.
8. Potential refund originals and their reversals must be excluded.

Invalid records must be retained in the quarantine dataset with their corresponding rejection reasons.

## Refund Identification

The source dataset does not provide a unique transaction identifier.

Potential refunds are identified using a transaction signature consisting of:

- Pickup timestamp
- Dropoff timestamp
- Pickup location
- Dropoff location
- Trip distance
- Absolute fare amount
- Absolute total amount

Both the original positive transaction and matching negative reversal are excluded.

This is a heuristic approach and must not be described as guaranteed refund identification.

## Data Quality Requirements

The following checks must pass before Gold processing:

- Bronze row count must equal valid plus quarantined row counts.
- Valid records must satisfy all business validation rules.
- Quarantined records must have a quarantine status and at least one rejection reason.

A critical quality-check failure must stop Gold processing and return a non-zero exit status.

## Idempotency and Month Isolation

- Rerunning a month must produce logically identical Gold records.
- Processing one month must not modify another month's Silver or Gold outputs.
- Use deterministic aggregation and DECIMAL types for financial calculations where appropriate.

## Timezone Handling

- Taxi pickup timestamps represent New York local time.
- Weather source timestamps are UTC.
- Convert weather timestamps to America/New_York before joining.
- Account for daylight saving time when matching hourly records.

## Development Guidelines

- Keep the implementation simple and easy to explain in a data engineering interview.
- Prefer DuckDB SQL for data transformations and aggregations.
- Avoid unnecessary frameworks, abstractions, and dependencies.
- Do not modify source datasets directly.
- Do not commit downloaded data files or generated Parquet outputs.
- Validate changes using the existing manual test scripts.
- Verify important output counts and aggregations independently before documenting results.

## Running the Pipeline

```bash
python pipeline.py --month 2024-02
python pipeline.py --month 2024-03
```

## Testing

Manual test scripts are available in the project root:

- `test_refunds_manual.py`
- `test_validation_manual.py`
- `test_quality_manual.py`
- `test_quality_orchestrator.py`
- `test_gold_manual.py`
- `test_weather_manual.py`

Run an individual script using:

```bash
python test_refunds_manual.py
```