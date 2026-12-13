import pytest
from weather_etl.transform import transform
from weather_etl.quality import validate


def test_duplicate(day, payload):
    row = transform(payload, day)
    validate([row], [day])
    with pytest.raises(ValueError):
        validate([row, row], [day])


@pytest.mark.parametrize("change", [dict(temp_avg_c=55), dict(rainfall_mm=-1),
                                      dict(humidity_avg_pct=float("nan"))])
def test_invalid(change, day, payload):
    with pytest.raises(ValueError):
        validate([transform(payload, day) | change], [day])
