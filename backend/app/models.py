from typing import Literal, Any
from pydantic import BaseModel


class Message(BaseModel):
    """Uma mensagem dentro de uma sessão.

    `content` é tipado como Any porque pode ser str (texto livre)
    ou um dict estruturado (ex.: action de submit de formulário).
    O agente decide como serializar isso para o prompt da LLM.
    """
    role: Literal["user", "assistant", "system"]
    content: Any


class ChatRequest(BaseModel):
    session_id: str
    message: Message


class TextResponse(BaseModel):
    type: Literal["text"] = "text"
    content: str


class A2UIResponse(BaseModel):
    type: Literal["a2ui"] = "a2ui"
    payload: dict  # validado em app/a2ui/schema.py antes de chegar aqui


class ChatResponse(BaseModel):
    response: TextResponse | A2UIResponse
