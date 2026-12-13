CREATE TABLE IF NOT EXISTS raw_weather (
    weather_date date PRIMARY KEY,
    payload jsonb NOT NULL,
    retrieved_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS daily_weather (
    weather_date date PRIMARY KEY REFERENCES raw_weather(weather_date),
    temp_min_c numeric NOT NULL,
    temp_avg_c numeric NOT NULL,
    temp_max_c numeric NOT NULL,
    humidity_avg_pct numeric NOT NULL CHECK (humidity_avg_pct BETWEEN 0 AND 100),
    wind_max_kmh numeric NOT NULL CHECK (wind_max_kmh BETWEEN 0 AND 400),
    rainfall_mm numeric NOT NULL CHECK (rainfall_mm BETWEEN 0 AND 2000),
    loaded_at timestamptz NOT NULL DEFAULT now(),
    CHECK (temp_min_c >= -20 AND temp_min_c <= temp_avg_c
           AND temp_avg_c <= temp_max_c AND temp_max_c <= 60)
);
