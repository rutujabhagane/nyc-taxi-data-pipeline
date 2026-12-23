# NYC Yellow Taxi Data Pipeline

## 1. Project Overview

This project implements an end-to-end data pipeline using Python and DuckDB to process NYC Yellow Taxi trip data for February and March 2024.

The pipeline ingests taxi trip data, taxi zone lookup data, and hourly weather data. It processes the data through Bronze, Silver, and Gold layers, applies data quality checks, and generates analytical datasets.

## 2. Architecture

The pipeline follows a Medallion Architecture:

- **Bronze:** Stores raw taxi trip data, zone lookup data, and weather data.
- **Silver:** Applies business rules, identifies potential refund transactions, and separates valid records from quarantined records.
- **Gold:** Generates analytical datasets for daily zone-level metrics and hourly trips with weather information.

## 3. Technologies Used

- Python
- DuckDB
- SQL
- Pandas
- PyArrow
- Requests
- Pytest

## 4. Project Structure

```text
nyc-taxi-data-pipeline/
├── data/
│   ├── bronze/
│   ├── silver/
│   │   ├── valid/
│   │   └── quarantine/
│   └── gold/
├── src/
│   ├── ingestion.py
│   ├── refunds.py
│   ├── validation.py
│   ├── silver.py
│   ├── quality_checks.py
│   └── gold.py
├── ai_logs/
├── business_questions.py
├── pipeline.py
├── config.py
├── explore_data.py
├── explore_quality.py
├── test_refunds_manual.py
├── test_validation_manual.py
├── test_quality_manual.py
├── test_quality_orchestrator.py
├── test_gold_manual.py
├── test_weather_manual.py
├── requirements.txt
├── CLAUDE.md
├── AI_NOTES.md
└── README.md
```

## 5. Setup

Clone the repository and navigate to the project directory.

Create and activate a virtual environment:

```bash
python -m venv venv
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## 6. Running the Pipeline

Run the pipeline for February 2024:

```bash
python pipeline.py --month 2024-02
```

Run the pipeline for March 2024:

```bash
python pipeline.py --month 2024-03
```

The pipeline automatically downloads the required source data into the Bronze layer if it is not already available.

## 7. Data Processing and Business Rules

### Bronze Layer

Stores the raw source datasets:

- NYC Yellow Taxi trip data
- Taxi zone lookup
- Hourly weather data from Open-Meteo

### Silver Layer

Records are classified as valid or quarantined based on the following rules:

- Pickup and dropoff timestamps must be present.
- Dropoff must be after pickup.
- Trip duration must not exceed 6 hours.
- Trip distance must be greater than 0 and no more than 100 miles.
- Total amount must be greater than 0.
- Fare amount must not be negative.
- Pickup timestamp must belong to the requested month.
- Potential refund originals and their reversals are excluded.

Each quarantined record includes the applicable validation reason(s).

### Gold Layer

Two analytical datasets are generated:

1. **Daily Zone Metrics**
   - Pickup date
   - Pickup zone
   - Total valid trips
   - Total revenue

2. **Hourly Trips with Weather**
   - Pickup hour
   - Total valid trips
   - Precipitation
   - Temperature

Weather timestamps are converted from UTC to America/New_York local time before joining with taxi data.

## 8. Data Quality Checks

Three critical quality checks run before Gold processing:

1. **Row Count Reconciliation:** Bronze records must equal valid records plus quarantined records.
2. **Valid Trip Integrity:** No invalid records should exist in the valid dataset.
3. **Quarantine Integrity:** All quarantined records must have a quarantine status and at least one reason.

If a critical quality check fails, Gold processing is stopped and the pipeline exits with an error.

## 9. Testing

The following scenarios were manually tested:

- Refund handling: Matching original and reversal transactions are identified and excluded.
- Validation: Business rules correctly classify records into valid and quarantined datasets.
- Quality checks: Critical failures prevent Gold processing.
- Weather processing: UTC timestamps are converted correctly to New York local time, including daylight saving time.
- Idempotency: Repeated runs produce logically identical Gold records.
- Month isolation: Running March does not modify February Gold outputs.

Manual test scripts are available in the project root.

## 10. Business Analysis

The pipeline produces datasets that can answer questions such as:

- What are the valid trip counts and total revenue for each month?
- Which five pickup zones had the highest number of valid trips in February?
- How many valid trips occurred during the March 23, 2024, 15:00–16:00 hour, and how much precipitation was recorded?
- How do average hourly trip volumes compare between rainy and dry hours?
- What are the most common reasons for quarantining February records?

Detailed query results and interpretations are documented below.

### Monthly Summary

| Month | Valid Trips | Revenue |
|---|---:|---:|
| February 2024 | 2,871,560 | $78,242,594.18 |
| March 2024 | 3,403,458 | $94,841,301.78 |

### February: Top 5 Pickup Zones

| Pickup Zone | Zone Name | Valid Trips |
|---:|---|---:|
| 161 | Midtown Center | 141,922 |
| 237 | Upper East Side South | 136,801 |
| 236 | Upper East Side North | 130,059 |
| 132 | JFK Airport | 117,588 |
| 162 | Midtown East | 102,271 |

### March 23, 2024: 15:00–16:00

- Valid trips: 7,131
- Precipitation: 12.7 mm
- Temperature: 8.8°C

### Rainy vs. Dry Hours

A rainy hour is defined as an hour with precipitation greater than or equal to 1 mm. A dry hour has 0 mm precipitation.

| Month | Dry Hours | Avg. Trips / Dry Hour | Rainy Hours | Avg. Trips / Rainy Hour |
|---|---:|---:|---:|---:|
| February | 609 | 4,161.01 | 22 | 3,851.36 |
| March | 618 | 4,447.90 | 55 | 6,022.58 |

The results show different patterns across the two months. February had lower average trip volume during rainy hours, while March had higher average trip volume during rainy hours.

These are descriptive comparisons and do not establish that rainfall caused the differences. Time of day, weekdays, and other factors may influence trip volumes.

### February Quarantine Summary

| Reason | Records |
|---|---:|
| Invalid distance | 68,225 |
| Potential refund | 62,366 |
| Negative fare | 40,655 |
| Invalid total amount | 36,518 |
| Duration exceeded | 1,736 |
| Invalid timestamp | 803 |
| Distance exceeded | 71 |
| Outside requested month | 15 |

The number of records across reasons can exceed the total quarantined records because a record can have multiple validation reasons.

Total quarantined records: **135,966**.

## 11. Assumptions and Limitations

- Refund identification uses a transaction signature because the source data does not provide a unique transaction reference. Matching is based on pickup and dropoff timestamps, pickup and dropoff locations, trip distance, and absolute fare and total amounts.
- This signature-based approach is heuristic and may not identify every refund or could match otherwise identical transactions.
- Weather data is sourced for a single New York City reference location and is matched to taxi pickup hours using New York local time.
- Rainy and dry hour comparisons are descriptive, not causal.
- Source data is stored locally in the Bronze layer and is not committed to the repository.
