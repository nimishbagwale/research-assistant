import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from scholar import api
from scholar.common import ScholarError
from scholar.limits import SlidingWindowLimiter


@pytest.fixture
def client(monkeypatch):
    saved = []
    monkeypatch.setattr(api, "limiter", SlidingWindowLimiter(3, 60))
    monkeypatch.setattr(api, "create_session", lambda user_id="anonymous": "session-1")
    monkeypatch.setattr(api, "append_to_session", lambda sid, query, response: saved.append((sid, query, response)))
    app = FastAPI()
    app.include_router(api.router)
    test_client = TestClient(app)
    test_client.saved = saved
    return test_client


def test_success_returns_data_and_saves_markdown_to_the_session(client, monkeypatch):
    monkeypatch.setattr(api, "run_tool", lambda tool, text, options: {"tool": tool, "markdown": "## Summary\nok", "options": options})
    response = client.post("/scholar", json={"tool": "explain", "input": "attention is all you need", "level": "expert"})
    assert response.status_code == 200
    body = response.json()
    assert body["session_id"] == "session-1" and body["options"]["level"] == "expert"
    assert client.saved == [("session-1", "Explain paper: attention is all you need", "## Summary\nok")]


def test_existing_session_id_is_reused(client, monkeypatch):
    monkeypatch.setattr(api, "run_tool", lambda tool, text, options: {"markdown": "x"})
    body = client.post("/scholar", json={"tool": "quiz", "input": "some paper", "session_id": "abc"}).json()
    assert body["session_id"] == "abc"


def test_user_errors_become_422_with_a_readable_message(client, monkeypatch):
    def fail(tool, text, options):
        raise ScholarError("That paper has no abstract available.")

    monkeypatch.setattr(api, "run_tool", fail)
    response = client.post("/scholar", json={"tool": "explain", "input": "some paper"})
    assert response.status_code == 422
    assert response.json()["detail"] == "That paper has no abstract available."
    assert client.saved == []


def test_unexpected_errors_do_not_leak_details(client, monkeypatch):
    def boom(tool, text, options):
        raise RuntimeError("database password is hunter2")

    monkeypatch.setattr(api, "run_tool", boom)
    response = client.post("/scholar", json={"tool": "novelty", "input": "some long idea text"})
    assert response.status_code == 500
    assert "hunter2" not in response.text


@pytest.mark.parametrize(
    "payload",
    [
        {"tool": "unknown", "input": "abc"},
        {"tool": "quiz", "input": "ab"},
        {"tool": "quiz", "input": "x" * 6001},
        {"tool": "quiz", "input": "valid input", "count": 2},
        {"tool": "quiz", "input": "valid input", "count": 11},
    ],
)
def test_invalid_payloads_are_rejected(client, payload):
    assert client.post("/scholar", json=payload).status_code == 422


def test_rate_limit_returns_429_per_client(client, monkeypatch):
    monkeypatch.setattr(api, "run_tool", lambda tool, text, options: {"markdown": "x"})
    payload = {"tool": "quiz", "input": "some paper"}
    headers = {"x-forwarded-for": "1.2.3.4, 10.0.0.1"}
    assert [client.post("/scholar", json=payload, headers=headers).status_code for _ in range(4)] == [200, 200, 200, 429]
    assert "try again" in client.post("/scholar", json=payload, headers=headers).json()["detail"]
    assert client.post("/scholar", json=payload, headers={"x-forwarded-for": "9.9.9.9"}).status_code == 200