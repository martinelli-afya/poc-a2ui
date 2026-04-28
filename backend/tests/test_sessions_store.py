from app.sessions.store import InMemorySessionStore
from app.models import Message


def test_get_unknown_session_returns_empty_history():
    store = InMemorySessionStore()
    assert store.get("never-seen") == []


def test_append_and_get_round_trip():
    store = InMemorySessionStore()
    msg = Message(role="user", content="oi")
    store.append("s1", msg)
    assert store.get("s1") == [msg]


def test_sessions_are_isolated():
    store = InMemorySessionStore()
    store.append("s1", Message(role="user", content="a"))
    store.append("s2", Message(role="user", content="b"))
    assert len(store.get("s1")) == 1
    assert len(store.get("s2")) == 1
    assert store.get("s1")[0].content == "a"
    assert store.get("s2")[0].content == "b"
