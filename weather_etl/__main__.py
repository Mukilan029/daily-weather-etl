import argparse
import logging
import os
from contextlib import ExitStack
from datetime import date, datetime, timedelta

import psycopg
from dotenv import load_dotenv

from .config import IST
from .extract import fetch, session
from .load import load, setup
from .quality import validate
from .transform import transform

logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--date", type=date.fromisoformat)
    group.add_argument("--backfill", type=int)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    today = datetime.now(IST).date()
    if args.date and args.date >= today:
        parser.error("Choose a completed day in Asia/Kolkata")
    if args.backfill is not None and not 1 <= args.backfill <= 92:
        parser.error("Backfill must be 1 to 92 days")
    days = (
        [args.date]
        if args.date
        else [today - timedelta(days=i) for i in range(args.backfill or 7, 0, -1)]
    )
    load_dotenv()
    with ExitStack() as stack:
        if not args.dry_run:
            conn = stack.enter_context(
                psycopg.connect(
                    os.environ["DATABASE_URL"], autocommit=True, connect_timeout=20
                )
            )
            setup(conn)
            if not args.date and not args.backfill:
                existing = conn.execute(
                    "SELECT weather_date FROM daily_weather "
                    "WHERE weather_date BETWEEN %s AND %s",
                    (days[0], days[-1]),
                ).fetchall()
                days = [d for d in days if d == days[-1] or (d,) not in existing]
        raw, rows = {}, []
        with session() as client:
            for day in days:
                logger.info("Fetching %s", day)
                raw[day] = fetch(client, day)
                rows.append(transform(raw[day], day))
        validate(rows, days)
        if not args.dry_run:
            load(conn, raw, rows)
        logger.info("%s %d days", "Validated" if args.dry_run else "Loaded", len(rows))


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
    )
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, psycopg.Error) as error:
        logger.error("%s: %s", type(error).__name__, error)
        raise SystemExit(1) from None
