from .config import HUM, LIMITS, TEMP, WIND


def check(day, field, value, bounds):
    low, high = bounds
    if not low <= value <= high:
        raise ValueError(f"{day} {field}={value!r} missing or outside {bounds}")


def validate(rows, expected):
    dates = [row["weather_date"] for row in rows]
    if not dates or len(set(dates)) != len(dates) or set(dates) != set(expected):
        raise ValueError(f"Missing, duplicate or unexpected dates: {dates}")
    for row in rows:
        day = row["weather_date"]
        for key, source in [
            ("temp_min_c", TEMP),
            ("temp_avg_c", TEMP),
            ("temp_max_c", TEMP),
            ("humidity_avg_pct", HUM),
            ("wind_max_kmh", WIND),
            ("rainfall_mm", "rainfall_mm"),
        ]:
            check(day, key, row[key], LIMITS[source])
        if not row["temp_min_c"] <= row["temp_avg_c"] <= row["temp_max_c"]:
            raise ValueError(f"{day} inconsistent temperatures: {row}")
