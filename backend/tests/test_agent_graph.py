from unittest.mock import MagicMock
from langchain_core.messages import AIMessage
from app.agent.graph import run_agent, _to_langchain_messages
from app.models import Message


class FakeLLM:
    def __init__(self, reply: str):
        self.reply = reply
        self.last_messages = None

    def invoke(self, messages):
        self.last_messages = messages
        return AIMessage(content=self.reply)


def test_run_agent_returns_llm_output():
    fake = FakeLLM("oi doutor")
    history = [Message(role="user", content="bom dia")]
    result = run_agent(history, llm=fake)
    assert result == "oi doutor"


def test_run_agent_includes_system_prompt():
    fake = FakeLLM("ok")
    run_agent([Message(role="user", content="x")], llm=fake)
    assert fake.last_messages[0].type == "system"
    assert "MÉDICO" in fake.last_messages[0].content


def test_action_message_is_serialized_to_prose():
    fake = FakeLLM("ok")
    history = [Message(role="user", content={
        "type": "action",
        "action_name": "submit_form",
        "surfaceId": "anam-1",
        "dataModel": {"queixa": "dor", "idade": 58},
    })]
    run_agent(history, llm=fake)
    user_msg = [m for m in fake.last_messages if m.type == "human"][0]
    assert "anam-1" in user_msg.content
    assert "queixa: dor" in user_msg.content
    assert "idade: 58" in user_msg.content
