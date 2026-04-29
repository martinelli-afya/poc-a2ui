"""Smoke test: caminho ponta-a-ponta da geração com Prescription.

Não chama OpenAI — usa FakeLLM retornando o few-shot canônico do
prompt v2. Garante que parser, validador e registry aceitam o
payload do componente de domínio sem nenhum tropeço.
"""
import json
from langchain_core.messages import AIMessage
from app.agent.graph import run_agent
from app.agent.output_parser import parse_llm_output
from app.models import Message


_PRESCRIPTION_PAYLOAD = {
    "a2ui_version": "0.8",
    "surfaceId": "rx-amox-1",
    "surfaceUpdate": {
        "components": [
            {"id": "root", "component": {"Column": {"children": ["rx", "submit"]}}},
            {"id": "rx", "component": {"Prescription": {
                "value": {"path": "/prescription"},
            }}},
            {"id": "submit", "component": {"Button": {
                "child": "lbl", "action": {"name": "submit_form"},
            }}},
            {"id": "lbl", "component": {"Text": {"text": "Salvar prescrição"}}},
        ],
    },
    "dataModelUpdate": {"prescription": {
        "medication": "Amoxicilina",
        "dose": 500, "doseUnit": "mg",
        "frequency": "3x ao dia (8/8h)",
        "route": "Oral",
        "duration": 7, "durationUnit": "dias",
    }},
    "beginRendering": {"surfaceId": "rx-amox-1", "root": "root"},
}


class FakeLLM:
    def __init__(self, reply: str):
        self.reply = reply

    def invoke(self, messages):
        return AIMessage(content=self.reply)


def test_prescription_payload_round_trips_through_parser():
    raw = json.dumps(_PRESCRIPTION_PAYLOAD, ensure_ascii=False)
    fake = FakeLLM(raw)
    history = [Message(role="user", content="prescreva amoxicilina")]

    output = run_agent(history, llm=fake)
    parsed = parse_llm_output(output)

    assert parsed.kind == "a2ui"
    assert parsed.payload["surfaceId"] == "rx-amox-1"
    rx = next(
        c for c in parsed.payload["surfaceUpdate"]["components"]
        if c["id"] == "rx"
    )
    assert "Prescription" in rx["component"]


def test_prescription_payload_in_markdown_fence_round_trips():
    raw = "Aqui o formulário:\n\n```json\n" + json.dumps(_PRESCRIPTION_PAYLOAD) + "\n```"
    fake = FakeLLM(raw)
    history = [Message(role="user", content="prescreva amoxicilina")]
    output = run_agent(history, llm=fake)
    parsed = parse_llm_output(output)
    assert parsed.kind == "a2ui"
