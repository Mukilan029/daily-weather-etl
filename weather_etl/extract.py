import json

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .config import HUM, IST, ROOT, TEMP, WIND


def session():
    client = requests.Session()
    retry = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods={"GET"},
        raise_on_status=False,
    )
    client.mount("https://", HTTPAdapter(max_retries=retry))
    return client


def fetch(client, day, directory=ROOT / "data/raw"):
    params = {
        "latitude": 13.0827,
        "longitude": 80.2707,
        "timezone": IST.key,
        "start_date": day.isoformat(),
        "end_date": day.isoformat(),
        "hourly": f"{TEMP},{HUM},{WIND}",
        "daily": "rain_sum,showers_sum",
    }
    response = client.get(
        "https://api.open-meteo.com/v1/forecast", params=params, timeout=(5, 30)
    )
    response.raise_for_status()
    payload = json.loads(response.content)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f"{day}.json").write_bytes(response.content)
    return payload
