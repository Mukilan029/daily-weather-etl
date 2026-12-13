# Chennai weather ETL

A Python pipeline for one row per completed Chennai day. It computes daily temperature extremes and mean, mean relative humidity, peak hourly wind speed and total rainfall. [Open-Meteo](https://open-meteo.com/en/docs) supplies model estimates at 13.0827° N, 80.2707° E. The fixture is an original response for 12 December 2026. Data and derived summaries are attributed to Open-Meteo under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The free API is intended for noncommercial use.

```mermaid
flowchart LR
  A[Open-Meteo] --> B[Requests]
  B --> C[Raw JSON files]
  B --> D[pandas daily aggregates]
  D --> E{Valid batch?}
  E -->|No| F[Log failure and exit]
  E -->|Yes| G[PostgreSQL transaction]
  G --> H[raw_weather]
  G --> I[daily_weather]
```

## Try it on Windows

From the project folder with Python 3.13 installed, run in PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m weather_etl --dry-run
python -m pytest --cov=weather_etl
```

Dry runs save JSON under `data/raw` and skip database access. Tests use fixtures. Set TEST_DATABASE_URL to an isolated PostgreSQL database to enable the transactional integration test. CI supplies PostgreSQL 16 automatically.

## Connect PostgreSQL

Create a [Neon Free project](https://console.neon.tech/) in AWS Singapore and create the database `weather_db`. Select that database in Connect. Copy .env.example to .env and replace the example URL with the TLS connection string. Keep it private. The role needs permission to create tables in the target schema. The first run applies [schema.sql](sql/schema.sql) automatically.

```powershell
python -m weather_etl --backfill 7
python -m weather_etl
python -m weather_etl --date 2026-12-12
```

Choose a recent completed date for replay. The Forecast API has a limited history. Backfills accept 1–92 days. Default runs refresh yesterday and fill gaps in the last seven completed Asia/Kolkata days. Use explicit backfills after longer outages.

## Data contract

| Table | Fields |
|---|---|
| raw_weather | weather_date (date primary key), payload (JSONB), retrieved_at (timestamptz) |
| daily_weather | weather_date (date primary and foreign key), temp_min_c, temp_avg_c, temp_max_c, humidity_avg_pct, wind_max_kmh, rainfall_mm (numeric), loaded_at (timestamptz) |

Identical readings collapse before checking for all 24 local hours. Missing values, conflicting hours, duplicate days and out-of-range readings fail the batch. Bounds are −20 to 60 °C, 0–100% humidity, 0–400 km/h wind and 0–2,000 mm rainfall. Rainfall combines rain_sum and showers_sum. Both tables retain the latest valid version per date. Files retain the latest extracted JSON, even if validation fails.

Run [analytics.sql](sql/analytics.sql) in the SQL editor for trailing averages, hottest days and monthly rainfall. Check coverage before interpreting partial months.

## Automation and troubleshooting

Publish on main. In GitHub Settings → Secrets and variables → Actions add DATABASE_URL as a repository secret. Under Actions select Daily Chennai weather → Run workflow. Verify seven matching dates on the initial run with

```sql
SELECT count(*), min(weather_date), max(weather_date)
FROM daily_weather JOIN raw_weather USING (weather_date);
```

Pushes and pull requests run tests without production credentials. The daily workflow runs tests first, targets 06:15 IST (00:45 UTC) and keeps JSON artifacts for seven days. Inspect failed steps in Actions. For HTTP failures check availability after retries. For validation errors inspect the dated artifact before replaying. For connection errors check the secret, TLS and database permissions. GitHub may delay runs or disable public schedules after 60 days of inactivity. Re-enable the workflow in Actions and run manually to recover.

## Optional container

```sh
docker build -t chennai-weather .
docker run --rm --env-file .env chennai-weather --backfill 7
```

