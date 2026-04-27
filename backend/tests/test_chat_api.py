def test_post_chat_returns_text_response(client):
    resp = client.post("/chat", json={
        "session_id": "s1",
        "message": {"role": "user", "content": "oi"},
    })
    assert resp.status_code == 200
    body = resp.json()
    assert body["response"]["type"] == "text"
    assert isinstance(body["response"]["content"], str)


def test_unknown_session_id_creates_new_session(client):
    resp = client.post("/chat", json={
        "session_id": "brand-new",
        "message": {"role": "user", "content": "oi"},
    })
    assert resp.status_code == 200


def test_history_persists_across_requests(client):
    client.post("/chat", json={
        "session_id": "s1",
        "message": {"role": "user", "content": "primeira"},
    })
    client.post("/chat", json={
        "session_id": "s1",
        "message": {"role": "user", "content": "segunda"},
    })
    # we'll expose history via a debug route for tests
    resp = client.get("/debug/sessions/s1")
    assert resp.status_code == 200
    history = resp.json()
    user_msgs = [m for m in history if m["role"] == "user"]
    assert len(user_msgs) == 2
    assert user_msgs[0]["content"] == "primeira"
    assert user_msgs[1]["content"] == "segunda"
