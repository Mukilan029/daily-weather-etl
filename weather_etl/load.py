from psycopg.types.json import Jsonb

from .config import ROOT


def setup(conn):
    conn.execute((ROOT / "sql/schema.sql").read_text(encoding="utf8"))


def load(conn, raw, rows):
    with conn.transaction():
        for row in rows:
            day = row["weather_date"]
            conn.execute(
                """
                INSERT INTO raw_weather(weather_date, payload) VALUES (%s, %s)
                ON CONFLICT (weather_date) DO UPDATE
                SET payload=excluded.payload, retrieved_at=now()
            """,
                (day, Jsonb(raw[day])),
            )
            conn.execute(
                """
                INSERT INTO daily_weather (weather_date, temp_min_c, temp_avg_c,
                    temp_max_c, humidity_avg_pct, wind_max_kmh, rainfall_mm)
                VALUES (%(weather_date)s, %(temp_min_c)s, %(temp_avg_c)s,
                    %(temp_max_c)s, %(humidity_avg_pct)s, %(wind_max_kmh)s, %(rainfall_mm)s)
                ON CONFLICT (weather_date) DO UPDATE SET
                    temp_min_c=excluded.temp_min_c, temp_avg_c=excluded.temp_avg_c,
                    temp_max_c=excluded.temp_max_c, humidity_avg_pct=excluded.humidity_avg_pct,
                    wind_max_kmh=excluded.wind_max_kmh, rainfall_mm=excluded.rainfall_mm,
                    loaded_at=now()
            """,
                row,
            )
