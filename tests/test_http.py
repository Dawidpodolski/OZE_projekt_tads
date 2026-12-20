import json
from datetime import datetime, timezone

import pytest
import requests

from app.services import http
from app.services.http import MAX_ATTEMPTS, get_json, make_session, wait_seconds

NOW = datetime(2026, 12, 19, 12, 0, 0, tzinfo=timezone.utc)


class FixedDatetime(datetime):
    @classmethod
    def now(cls, tz=None):
        return NOW


def make_response(status_code, headers=None, body=None):
    response = requests.Response()
    response.status_code = status_code
    response.headers.update(headers or {})
    response._content = json.dumps(body).encode() if body is not None else b""
    response.url = "https://example.test/api"
    return response


@pytest.fixture
def sleeps(monkeypatch):
    recorded = []
    monkeypatch.setattr(http.time, "sleep", recorded.append)
    return recorded


@pytest.fixture
def fixed_now(monkeypatch):
    monkeypatch.setattr(http, "datetime", FixedDatetime)


def fake_session(monkeypatch, responses):
    session = make_session()
    calls = []
    queue = list(responses)

    def fake_get(url, params=None, timeout=None):
        calls.append({"url": url, "params": params, "timeout": timeout})
        return queue.pop(0)

    monkeypatch.setattr(session, "get", fake_get)
    return session, calls


@pytest.mark.parametrize(("attempt", "expected"), [(0, 1.0), (1, 2.0), (2, 4.0), (3, 8.0)])
def test_wait_seconds_without_retry_after_uses_backoff(attempt, expected):
    assert wait_seconds(make_response(503), attempt) == expected


@pytest.mark.parametrize(
    ("retry_after", "expected"),
    [
        ("7", 7.0),
        ("0", 0.0),
        ("3600", 60.0),
    ],
)
def test_wait_seconds_with_retry_after_in_seconds(retry_after, expected):
    assert wait_seconds(make_response(429, {"Retry-After": retry_after}), 0) == expected


@pytest.mark.parametrize(
    ("retry_after", "expected"),
    [
        ("Sat, 19 Dec 2026 12:00:30 GMT", 30.0),
        ("Sat, 19 Dec 2026 11:59:00 GMT", 0.0),
        ("Sat, 19 Dec 2026 13:00:00 GMT", 60.0),
        ("Sat, 19 Dec 2026 12:00:10 -0000", 10.0),
    ],
)
def test_wait_seconds_with_retry_after_as_date(fixed_now, retry_after, expected):
    assert wait_seconds(make_response(503, {"Retry-After": retry_after}), 0) == expected


def test_wait_seconds_with_unreadable_retry_after_uses_backoff():
    assert wait_seconds(make_response(503, {"Retry-After": "abc"}), 2) == 4.0


def test_get_json_returns_body_on_first_success(monkeypatch, sleeps):
    session, calls = fake_session(monkeypatch, [make_response(200, body={"value": 1})])

    result = get_json(session, "https://example.test/api", params={"q": "x"})

    assert result == {"value": 1}
    assert calls == [{"url": "https://example.test/api", "params": {"q": "x"}, "timeout": 30}]
    assert sleeps == []


def test_get_json_retries_on_server_error(monkeypatch, sleeps):
    session, calls = fake_session(
        monkeypatch,
        [make_response(503), make_response(502), make_response(200, body=[1, 2])],
    )

    assert get_json(session, "https://example.test/api") == [1, 2]
    assert len(calls) == 3
    assert sleeps == [1.0, 2.0]


def test_get_json_respects_retry_after(monkeypatch, sleeps):
    session, _ = fake_session(
        monkeypatch,
        [make_response(429, {"Retry-After": "5"}), make_response(200, body={})],
    )

    assert get_json(session, "https://example.test/api") == {}
    assert sleeps == [5.0]


def test_get_json_raises_after_last_attempt(monkeypatch, sleeps):
    session, calls = fake_session(monkeypatch, [make_response(503) for _ in range(MAX_ATTEMPTS)])

    with pytest.raises(requests.HTTPError):
        get_json(session, "https://example.test/api")

    assert len(calls) == MAX_ATTEMPTS
    assert sleeps == [1.0, 2.0, 4.0]


def test_get_json_does_not_retry_client_error(monkeypatch, sleeps):
    session, calls = fake_session(monkeypatch, [make_response(404)])

    with pytest.raises(requests.HTTPError):
        get_json(session, "https://example.test/api")

    assert len(calls) == 1
    assert sleeps == []
