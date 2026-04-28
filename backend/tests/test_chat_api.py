import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient
from app.main import create_app


@pytest.fixture
def client():
    return TestClient(create_app())


@pytest.fixture
def mock_llm_text():
    with patch("app.api.chat.run_agent", return_value="Olá doutor."):
        yield


@pytest.fixture
def mock_llm_a2ui():
    payload = '{"a2ui_version":"0.8","surfaceId":"s","surfaceUpdate":{"components":[{"id":"r","component":{"Text":{"text":"hi"}}}]},"dataModelUpdate":{},"beginRendering":{"surfaceId":"s","root":"r"}}'
    with patch("app.api.chat.run_agent", return_value=payload):
        yield


def test_post_chat_text_response(client, mock_llm_text):
    resp = client.post("/chat", json={
        "session_id": "s1",
        "message": {"role": "user", "content": "oi"},
    })
    assert resp.status_code == 200
    body = resp.json()
    assert body["response"]["type"] == "text"
    assert body["response"]["content"] == "Olá doutor."


def test_post_chat_a2ui_response(client, mock_llm_a2ui):
    resp = client.post("/chat", json={
        "session_id": "s2",
        "message": {"role": "user", "content": "monta um form"},
    })
    assert resp.status_code == 200
    body = resp.json()
    assert body["response"]["type"] == "a2ui"
    assert body["response"]["payload"]["a2ui_version"] == "0.8"


def test_history_persists(client, mock_llm_text):
    client.post("/chat", json={"session_id": "s3", "message": {"role": "user", "content": "primeira"}})
    client.post("/chat", json={"session_id": "s3", "message": {"role": "user", "content": "segunda"}})
    history = client.get("/debug/sessions/s3").json()
    user_msgs = [m for m in history if m["role"] == "user"]
    assert len(user_msgs) == 2


def test_unknown_session_creates_new(client, mock_llm_text):
    resp = client.post("/chat", json={
        "session_id": "brand-new",
        "message": {"role": "user", "content": "oi"},
    })
    assert resp.status_code == 200


def test_llm_failure_returns_friendly_text(client):
    with patch("app.api.chat.run_agent", side_effect=Exception("boom")):
        resp = client.post("/chat", json={
            "session_id": "s4",
            "message": {"role": "user", "content": "oi"},
        })
    assert resp.status_code == 200
    assert resp.json()["response"]["type"] == "text"
    assert "instabilidade" in resp.json()["response"]["content"]
