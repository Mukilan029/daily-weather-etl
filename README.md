# Chennai weather ETL

[![Tests](https://github.com/Mukilan029/chennai-weather-etl/actions/workflows/ci.yml/badge.svg)](https://github.com/Mukilan029/chennai-weather-etl/actions/workflows/ci.yml)
[![Daily load](https://github.com/Mukilan029/chennai-weather-etl/actions/workflows/daily_etl.yml/badge.svg)](https://github.com/Mukilan029/chennai-weather-etl/actions/workflows/daily_etl.yml)

Every morning at **06:15 IST**, a Python job fetches the previous day's weather for Chennai from Open-Meteo. It checks all 24 hourly readings and writes one daily summary to PostgreSQL alongside the source response.

## A day in Chennai

The [sample response](tests/fixtures/chennai.json) for 12 December 2026 produces this row in `daily_weather`.

| Date | Low °C | Mean °C | High °C | Mean humidity | Peak wind | Rain |
|---|---:|---:|---:|---:|---:|---:|
| 2026-12-12 | 23.0 | 26.38 | 29.7 | 70.83% | 11.8 km/h | 0.0 mm |

The mean uses all 24 hourly temperatures. Peak wind is the highest hourly wind speed at 10 metres. Rainfall includes both rain and showers.

[SQL queries](sql/analytics.sql) cover the seven-day moving average, the five hottest days and monthly rainfall. The monthly query reports the number of days available so you can spot partial months.

## How the pipeline works

```mermaid
flowchart LR
    A[Open-Meteo] --> B[Python requests]
    B --> C[Raw JSON file]
    B --> D[pandas]
    D --> E{Checks pass?}
    E -->|No| F[Log and stop]
    E -->|Yes| G[PostgreSQL upsert]
    G --> H[raw_weather]
    G --> I[daily_weather]
```

**Day boundaries.** Each request covers one calendar day in `Asia/Kolkata`. The job removes identical readings and checks each timestamp against the expected hours from midnight through 23:00. A missing hour or two different readings for the same hour stops the batch.

**Validation.** The [quality checks](weather_etl/quality.py) reject missing values, duplicate dates and inconsistent temperature summaries. The [configured limits](weather_etl/config.py) allow temperatures from −20 to 60 °C, humidity from 0 to 100%, wind speeds up to 400 km/h and rainfall up to 2,000 mm per day.

**Recovery.** A first run loads seven completed days. Later runs refresh yesterday and fill any gaps in that window. For example, if the Tuesday run fails, Wednesday's run loads Monday and Tuesday together.

**Storage.** Both [tables](sql/schema.sql) use `weather_date` as the primary key. A single transaction updates the JSONB payload in `raw_weather` and the summary in `daily_weather`. If either write fails, both roll back. Replaying a date replaces its previous values.

## Run locally

Use Python 3.13. You can try the full extraction and validation steps without a database or API key.

```sh
git clone https://github.com/Mukilan029/chennai-weather-etl.git
cd chennai-weather-etl
python -m venv .venv
```

Activate the environment with `.\.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` on macOS and Linux.

```sh
python -m pip install -r requirements-dev.txt
python -m weather_etl --dry-run
```

Inspect the dated responses in `data/raw/`. A dry run skips all database access.

### Load PostgreSQL

Create a database named `weather_db` locally or on [Neon](https://console.neon.tech/). Copy [the environment template](.env.example) to `.env` and set `DATABASE_URL` to the connection string. The first run creates the tables, so the role needs permission to create them. Keep credentials out of Git.

| Command | Purpose |
|---|---|
| `python -m weather_etl` | Run the daily job |
| `python -m weather_etl --backfill 14` | Reload the last 14 completed days |
| `python -m weather_etl --date YYYY-MM-DD` | Replay a specific recent day |

Backfills accept 1–92 days. Check the loaded date range with this query.

```sql
SELECT count(*) AS matched_days,
       min(weather_date) AS first_day,
       max(weather_date) AS last_day
FROM daily_weather
JOIN raw_weather USING (weather_date);
```

### Tests

Run `python -m pytest --cov=weather_etl`. The tests use saved weather data and simulated HTTP failures. Set `TEST_DATABASE_URL` to a separate test database to include the upsert and rollback test. GitHub Actions provides PostgreSQL 16 for every push and pull request.

### Docker

```sh
docker build -t chennai-weather .
docker run --rm --env-file .env chennai-weather
```

## Scheduled runs

The [daily workflow](.github/workflows/daily_etl.yml) runs the tests before loading data. To deploy a fork, add `DATABASE_URL` under **Settings → Secrets and variables → Actions**. Choose **Actions → Daily Chennai weather → Run workflow** on `main` for the initial load.

If a run fails, check the job log for the affected date. The extractor retries transient HTTP failures up to three times. GitHub retains the raw JSON artifacts for seven days so you can inspect rejected readings. Rerun the workflow after the issue clears. Use a backfill for gaps older than a week.

GitHub can [pause scheduled workflows](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule) after 60 days of inactivity in a public repository. Re-enable the workflow in the Actions tab if needed.

## Data source

[Open-Meteo Forecast API](https://open-meteo.com/en/docs) provides model estimates for Chennai at 13.0827° N, 80.2707° E. The sample and derived daily statistics use Open-Meteo data under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This project uses the free noncommercial API.
