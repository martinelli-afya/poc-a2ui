from collections import defaultdict
from app.models import Message


class InMemorySessionStore:
    """Histórico por sessão em memória. POC; perde tudo no restart.

    Interface intencionalmente pequena (get/append) para facilitar
    troca por Redis/SQLite no futuro sem mexer no resto do código.
    """

    def __init__(self) -> None:
        self._sessions: dict[str, list[Message]] = defaultdict(list)

    def get(self, session_id: str) -> list[Message]:
        return list(self._sessions[session_id])

    def append(self, session_id: str, message: Message) -> None:
        self._sessions[session_id].append(message)
