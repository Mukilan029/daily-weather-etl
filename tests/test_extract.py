from unittest.mock import Mock

import pytest
import requests

from weather_etl.extract import fetch, session


def test_retry_policy():
    with session() as client:
        retry = client.get_adapter("https://").max_retries
        assert retry.total == 3 and retry.is_retry("GET", 503)
        assert not retry.is_retry("GET", 400)


@pytest.mark.parametrize("error", [requests.Timeout, requests.HTTPError, ValueError])
def test_failure(day, tmp_path, error):
    client = Mock()
    client.get.return_value.content = b"bad json"
    if error == requests.Timeout:
        client.get.side_effect = error
    elif error == requests.HTTPError:
        client.get.return_value.raise_for_status.side_effect = error
    with pytest.raises(error):
        fetch(client, day, tmp_path)
    assert not list(tmp_path.iterdir())
