import pytest

from weather_etl.quality import validate
from weather_etl.transform import transform


def test_duplicate(day, payload):
    row = transform(payload, day)
    validate([row], [day])
    with pytest.raises(ValueError):
        validate([row, row], [day])


@pytest.mark.parametrize(
    "change",
    [{"temp_avg_c": 55}, {"rainfall_mm": -1}, {"humidity_avg_pct": float("nan")}],
)
def test_invalid(change, day, payload):
    with pytest.raises(ValueError):
        validate([transform(payload, day) | change], [day])
