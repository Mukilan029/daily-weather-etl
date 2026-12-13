import pandas as pd

from .config import HUM, IST, LIMITS, TEMP, WIND
from .quality import check


def transform(data, day):
    daily = data["daily"]
    if daily["time"] != [day.isoformat()] or data["utc_offset_seconds"] != 19800:
        raise ValueError(f"{day} unexpected daily date or UTC offset")
    hours = pd.DataFrame(data["hourly"])[["time", TEMP, HUM, WIND]]
    hours["time"] = pd.to_datetime(
        hours.time, format="ISO8601", errors="coerce"
    ).dt.tz_localize(IST)
    for key in (TEMP, HUM, WIND):
        hours[key] = pd.to_numeric(hours[key], errors="coerce")
        for value in hours[key]:
            check(day, key, value, LIMITS[key])
    hours = hours.drop_duplicates().sort_values("time")
    expected = pd.date_range(str(day), periods=24, freq="h", tz=IST)
    if not pd.DatetimeIndex(hours.time).equals(expected):
        raise ValueError(
            f"{day} incomplete or conflicting hours: {hours.time.tolist()}"
        )
    rain = 0.0
    for key in ("rain_sum", "showers_sum"):
        (value,) = daily[key]
        value = float(pd.to_numeric(value, errors="coerce"))
        check(day, key, value, LIMITS["rainfall_mm"])
        rain += value
    return {
        "weather_date": day,
        "temp_min_c": float(hours[TEMP].min()),
        "temp_max_c": float(hours[TEMP].max()),
        "temp_avg_c": round(float(hours[TEMP].mean()), 2),
        "humidity_avg_pct": round(float(hours[HUM].mean()), 2),
        "wind_max_kmh": float(hours[WIND].max()),
        "rainfall_mm": round(rain, 2),
    }
