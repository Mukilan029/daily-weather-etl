import sys
from datetime import datetime
from unittest.mock import MagicMock

import pytest

from weather_etl import __main__ as cli


@pytest.fixture
def pipeline(monkeypatch, payload):
    class Clock(datetime):
        @classmethod
        def now(cls, tz):
            return cls(2026, 12, 13, 6, 15, tzinfo=tz)

    def response(client, day):
        result = {
            **payload,
            "daily": dict(payload["daily"]),
            "hourly": dict(payload["hourly"]),
        }
        result["daily"]["time"] = [day.isoformat()]
        result["hourly"]["time"] = [f"{day}T{hour:02}:00" for hour in range(24)]
        return result

    mock = MagicMock()
    monkeypatch.setattr(cli, "datetime", Clock)
    monkeypatch.setattr(cli, "fetch", response)
    monkeypatch.setattr(cli, "load", mock.load)
    monkeypatch.setattr(cli.psycopg, "connect", mock.connect)
    monkeypatch.setenv("DATABASE_URL", "unused")
    monkeypatch.setattr(sys, "argv", ["weather_etl"])
    return mock


def test_dry_run(pipeline):
    sys.argv.append("--dry-run")
    cli.main()
    pipeline.connect.assert_not_called()
    pipeline.load.assert_not_called()


def test_recover_gap_and_refresh_yesterday(pipeline, day):
    conn = pipeline.connect.return_value.__enter__.return_value
    conn.execute.return_value.fetchall.return_value = [
        (day.replace(day=d),) for d in (6, 7, 8, 10, 11, 12)
    ]
    cli.main()
    assert list(pipeline.load.call_args.args[1]) == [day.replace(day=9), day]


def test_backfill(pipeline):
    sys.argv.extend(["--backfill", "7"])
    cli.main()
    assert len(pipeline.load.call_args.args[2]) == 7


def test_reject_partial_batch(pipeline, monkeypatch, day):
    fetch = cli.fetch

    def corrupted(client, target):
        data = fetch(client, target)
        if target == day:
            data["daily"]["rain_sum"] = [None]
        return data

    monkeypatch.setattr(cli, "fetch", corrupted)
    with pytest.raises(ValueError):
        cli.main()
    pipeline.load.assert_not_called()


@pytest.mark.parametrize("args", [["--date", "2026-12-13"], ["--backfill", "93"]])
def test_invalid_window(pipeline, args):
    sys.argv.extend(args)
    with pytest.raises(SystemExit):
        cli.main()
    pipeline.connect.assert_not_called()
