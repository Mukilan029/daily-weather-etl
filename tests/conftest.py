import json
from datetime import date

import pytest

from weather_etl.config import ROOT


@pytest.fixture
def day():
    return date(2026, 12, 12)


@pytest.fixture
def payload():
    return json.loads((ROOT / "tests/fixtures/chennai.json").read_bytes())
