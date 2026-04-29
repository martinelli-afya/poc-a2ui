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


from app.agent.prompts import serialize_action_message


def test_serialize_action_with_nested_subobject():
    payload = {
        "type": "action",
        "action_name": "submit_form",
        "surfaceId": "rx-1",
        "dataModel": {
            "prescription": {
                "medication": "Amoxicilina",
                "dose": 500,
                "doseUnit": "mg",
                "frequency": "3x ao dia (8/8h)",
                "route": "Oral",
                "duration": 7,
                "durationUnit": "dias",
            }
        },
    }
    out = serialize_action_message(payload)
    # Header da surface
    assert "rx-1" in out
    # Top-level key visible
    assert "- prescription:" in out
    # Sub-keys indented under it
    assert "  - medication: Amoxicilina" in out
    assert "  - dose: 500" in out
    assert "  - frequency: 3x ao dia (8/8h)" in out


def test_serialize_action_with_scalar_only_unchanged():
    """Backward compat: forms sem sub-objeto seguem com formato antigo."""
    payload = {
        "type": "action",
        "action_name": "submit_form",
        "surfaceId": "anam-1",
        "dataModel": {"queixa": "dor", "idade": 58},
    }
    out = serialize_action_message(payload)
    assert "- queixa: dor" in out
    assert "- idade: 58" in out
