import os

import psycopg
import pytest

from weather_etl.load import load, setup
from weather_etl.transform import transform


@pytest.mark.skipif(not os.getenv("TEST_DATABASE_URL"), reason="needs test PostgreSQL")
def test_atomic_upsert(day, payload):
    with psycopg.connect(os.environ["TEST_DATABASE_URL"]) as conn:
        conn.execute("CREATE SCHEMA etl_test")
        conn.execute("SET LOCAL search_path TO etl_test")
        setup(conn)
        row = transform(payload, day)
        for _ in range(2):
            load(conn, {day: payload}, [row])
        with pytest.raises(psycopg.errors.CheckViolation):
            load(conn, {day: {}}, [row | {"rainfall_mm": -1}])
        assert conn.execute("SELECT payload FROM raw_weather").fetchall() == [
            (payload,)
        ]
        assert conn.execute("SELECT count(*) FROM daily_weather").fetchone() == (1,)
        conn.rollback()
