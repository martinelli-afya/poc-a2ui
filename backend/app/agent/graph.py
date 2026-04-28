"""LangChain wrapper: histórico → ChatOpenAI → output bruto.

Não decide nada sobre A2UI vs texto — só faz a chamada à LLM.
A discriminação é feita em `output_parser.parse_llm_output`.

ADR 0008 explica por que LangChain (não openai-python direto).
"""
import json
import os
from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
)
from langchain_openai import ChatOpenAI
from app.agent.prompts import SYSTEM_PROMPT, serialize_action_message
from app.models import Message


def build_chat_model() -> ChatOpenAI:
    """Cria ChatOpenAI lendo env. `base_url` opcional para Azure/gateways."""
    return ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o"),
        api_key=os.getenv("OPENAI_API_KEY"),
        base_url=os.getenv("OPENAI_API_URL") or None,
        temperature=0.2,
    )


def _to_langchain_messages(history: list[Message]) -> list[BaseMessage]:
    """Converte nosso formato interno para o formato LangChain.

    `Message.content` pode ser string ou dict (action). Ações são
    serializadas como prosa via `serialize_action_message`.
    """
    out: list[BaseMessage] = [SystemMessage(content=SYSTEM_PROMPT)]
    for m in history:
        content = m.content
        if isinstance(content, dict) and content.get("type") == "action":
            content = serialize_action_message(content)
        elif isinstance(content, dict):
            # Assistant A2UI payload from earlier turn; serialize as JSON
            # (not str(content) — that produces Python repr, not valid JSON)
            content = json.dumps(content, ensure_ascii=False)
        elif not isinstance(content, str):
            content = str(content)

        if m.role == "user":
            out.append(HumanMessage(content=content))
        elif m.role == "assistant":
            out.append(AIMessage(content=content))
        # role == "system" é skip — já temos o nosso
    return out


def run_agent(history: list[Message], llm: ChatOpenAI | None = None) -> str:
    """Roda uma volta do agente. Retorna o output BRUTO da LLM."""
    chat = llm or build_chat_model()
    messages = _to_langchain_messages(history)
    response = chat.invoke(messages)
    return response.content if isinstance(response.content, str) else str(response.content)
