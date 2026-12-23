# AI_NOTES.md

## 1. AI Tools and Work Split

**AI tool used:** ChatGPT

ChatGPT was used as a development assistant throughout the assignment.

The work was divided as follows:

- **AI assistance:** Helped understand requirements, plan the pipeline structure, write and review Python/SQL code, investigate data-quality issues, troubleshoot errors, and prepare documentation.
- **My contribution:** Set up the project, executed the code, inspected actual datasets, reviewed query results, investigated refund matching, tested pipeline behavior, verified outputs, and made implementation decisions.

I reviewed and executed the generated code rather than relying on AI-generated results without verification.

## 2. Three Useful Prompts

### Prompt 1: Designing the data pipeline

"Help me design a simple end-to-end data pipeline using Python and DuckDB with Bronze, Silver, and Gold layers. Keep the implementation suitable for a 2–3 hour data engineering assignment."

**Why it helped:** It provided a clear implementation plan and helped organize the project into manageable modules without introducing unnecessary complexity.

### Prompt 2: Investigating refund transactions

"The taxi dataset does not contain a unique transaction ID. How can I identify an original transaction and its corresponding negative reversal without accidentally multiplying records?"

**Why it helped:** It led to a signature-based refund matching approach and the use of EXISTS to avoid duplicate records caused by self-joins. It also highlighted the limitations of heuristic matching.

### Prompt 3: Verifying pipeline idempotency

"How can I verify that rerunning the pipeline produces logically identical Gold data, even if the Parquet file hashes are different?"

**Why it helped:** It led to comparing the actual records in both outputs using DuckDB EXCEPT ALL in both directions. This helped identify minor floating-point aggregation differences and motivated using DECIMAL for revenue calculations.

## 3. AI Mistake and How It Was Detected

During weather integration, an initial approach did not correctly account for the difference between weather timestamps in UTC and taxi pickup timestamps in New York local time.

This could have resulted in incorrect hourly weather matching.

I identified the issue by inspecting the source timestamps and comparing them with taxi pickup timestamps. I corrected the implementation by converting UTC weather timestamps to the America/New_York timezone before joining.

I also checked the daylight saving time transition on March 10, 2024. The local hourly data correctly skips 02:00, confirming that the timezone conversion was working as expected.

## 4. Independently Verified Result

I independently verified the February 2024 valid trip count.

**Verified result: 2,871,560 valid trips.**

Verification approach:

1. Read the Silver valid Parquet dataset directly using DuckDB.
2. Counted the records independently.
3. Compared the result with the February Gold daily metrics aggregated across all dates and pickup zones.
4. Confirmed that both results matched.

I also verified that the Gold output remained logically identical after rerunning the February pipeline by comparing records in both directions using EXCEPT ALL.

This ensured that the result was not simply accepted from AI-generated output or pipeline log messages.

## 5. Key Learning

This assignment reinforced the importance of independently validating AI-assisted code, especially around data quality, transaction matching, timezone handling, and idempotency.

AI was useful for accelerating development and debugging, but the final implementation decisions and verification of results remained my responsibility.