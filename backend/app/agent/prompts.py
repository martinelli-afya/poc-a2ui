"""System prompt e few-shots para o agente médico.

A partir de Sprint 2 o prompt é GERADO iterando
``catalog/v0_8/catalog.json`` via ``prompt_builder.build_system_prompt``.
A cópia humana renderizada está em ``docs/prompts/system-prompt-v3.md``.
Quando alterar o catálogo (adicionar componente, mudar enum), regerar
a cópia humana com ``python -c "from app.agent.prompts import SYSTEM_PROMPT; print(SYSTEM_PROMPT)" > docs/prompts/system-prompt-v3.md``.
"""
from app.a2ui.catalog import CATALOG
from app.agent.prompt_builder import build_system_prompt


SYSTEM_PROMPT: str = build_system_prompt(CATALOG)


def serialize_action_message(action_payload: dict) -> str:
    """Converte uma submissão de form em prosa para a LLM raciocinar.

    Entrada: ``{"type":"action","action_name":"submit_form","surfaceId":"...","dataModel":{...}}``
    Saída: texto humano linha-a-linha. Sub-objetos (1 nível) são
    expandidos com indentação de 2 espaços. Estruturas mais profundas
    caem em ``str()`` (Python repr) — POC não usa.
    """
    surface_id = action_payload.get("surfaceId", "<unknown>")
    data = action_payload.get("dataModel", {})
    lines = [f"[Form submission] Surface '{surface_id}':"]
    for key, value in data.items():
        if isinstance(value, dict):
            lines.append(f"- {key}:")
            for subkey, subvalue in value.items():
                lines.append(f"  - {subkey}: {subvalue}")
        else:
            lines.append(f"- {key}: {value}")
    return "\n".join(lines)
