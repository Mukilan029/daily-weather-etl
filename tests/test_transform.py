import pytest

from weather_etl.config import HUM, TEMP, WIND
from weather_etl.transform import transform


def test_aggregates(payload, day):
    hours = payload["hourly"]
    hours[TEMP] = list(map(str, range(24)))
    hours[HUM] = [75] * 24
    hours[WIND] = list(range(24))
    for values in hours.values():
        values.append(values[0])
    payload["daily"].update(rain_sum=[2], showers_sum=[1.5])
    assert transform(payload, day) == {
        "weather_date": day,
        "temp_min_c": 0,
        "temp_avg_c": 11.5,
        "temp_max_c": 23,
        "humidity_avg_pct": 75,
        "wind_max_kmh": 23,
        "rainfall_mm": 3.5,
    }


@pytest.mark.parametrize(
    "field,value",
    [(TEMP, None), (TEMP, 500), (HUM, 110), (WIND, -1), ("time", "invalid")],
)
def test_bad_hour(payload, day, field, value):
    payload["hourly"][field][0] = value
    with pytest.raises(ValueError):
        transform(payload, day)


def test_conflict(payload, day):
    payload["hourly"]["time"][0] = payload["hourly"]["time"][1]
    with pytest.raises(ValueError):
        transform(payload, day)
