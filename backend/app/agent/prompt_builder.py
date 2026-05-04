"""Gera o system prompt iterando o catálogo JSON.

A estrutura externa do prompt (texto sobre quando responder em
texto vs A2UI, regras estritas, tom) vive como constantes de texto
neste módulo. Os blocos dinâmicos (lista de tipos, seções por
componente de domínio, formato de submissão) são gerados iterando
``catalog["components"]``.

Adicionar componente novo = editar 1 arquivo JSON. ZERO mudança
neste módulo a cada componente novo (a não ser que mude estrutura
de prompt em si).
"""
from __future__ import annotations
from typing import Any
import json


_ROLE_HEADER = """\
Você é um assistente clínico. O usuário do chat é um MÉDICO em
atendimento ao paciente. Seu papel é apoiá-lo gerando formulários
estruturados quando ele precisar coletar dados (anamnese, prescrição,
solicitação de exames, etc.) e respondendo em texto curto e direto
quando a pergunta for conceitual ou a tarefa não exigir formulário."""


_WHEN_TEXT = """\
# Quando responder em TEXTO

- Perguntas conceituais ("qual a dose máxima de X?", "diferença entre Y e Z").
- Continuação de conversa após formulário ("ok, próximo passo").
- Confirmações curtas, esclarecimentos."""


_WHEN_A2UI = """\
# Quando responder com FORMULÁRIO A2UI

- Médico pede explicitamente: "monta uma anamnese", "ficha de prescrição".
- Médico descreve um cenário onde estruturar dados ajuda: "preciso registrar
  os sintomas do paciente cardiopata"."""


_STRICT_RULES = """\
## Regras estritas

- IDs únicos dentro do form.
- `beginRendering.root` referencia o `Column` que envolve tudo.
- Toda `value: {path: "/x"}` deve ter `x` em `dataModelUpdate`.
- Sempre incluir um `Button` final com `action.name == "submit_form"`.
- `dataModelUpdate` em geral é objeto plano. Componentes de domínio
  usam sub-objeto canônico no path declarado."""


_TONE = """\
## Tom

Profissional, direto, em português brasileiro. Linguagem clínica adequada.
Sem floreios. Sem auto-referência ("como assistente, eu...")."""


def _render_payload_format(version: str) -> str:
    return f"""\
# Como gerar A2UI

Ao gerar formulário, responda APENAS com um único bloco JSON A2UI v{version} —
sem texto antes ou depois, sem markdown wrapper. Schema:

```
{{
  "a2ui_version": "{version}",
  "surfaceId": "<slug-único-do-form>",
  "surfaceUpdate": {{
    "components": [
      {{ "id": "<unique>", "component": {{ "<Type>": {{ ...props }} }} }}
    ]
  }},
  "dataModelUpdate": {{ "<field_name>": null_or_default }},
  "beginRendering": {{ "surfaceId": "<mesmo>", "root": "<id-da-Column-raiz>" }}
}}
```"""


def _render_component_types(catalog: dict) -> str:
    """Lista todos os tipos disponíveis. Domínio ganha referência à seção."""
    n = len(catalog["components"])
    lines = [f"## Component types permitidos ({n})", ""]
    for name, defn in catalog["components"].items():
        if "data" in defn:
            lines.append(f"- `{name}` — componente de domínio (ver seção dedicada abaixo).")
        else:
            lines.append(f"- `{name}` — primitivo.")
    return "\n".join(lines)


def _format_enum(values: list[str]) -> str:
    """Formata uma lista de valores como bullets entre chaves."""
    return ", ".join(repr(v) for v in values)


def _extract_enum(prop: dict) -> list[str] | None:
    """Extrai enum de uma propriedade JSON Schema, considerando oneOf [enum, null]."""
    if "enum" in prop:
        return prop["enum"]
    if "oneOf" in prop:
        for branch in prop["oneOf"]:
            if "enum" in branch:
                return branch["enum"]
    return None


def _render_field_type(field_name: str, prop: dict, optional: bool) -> str:
    """Render uma linha descrevendo o tipo de um sub-campo."""
    enum = _extract_enum(prop)
    nullable = optional or (
        "oneOf" in prop and any(b.get("type") == "null" for b in prop["oneOf"])
    )
    suffix = " ou null" if nullable else ""

    if enum is not None:
        return f"- `{field_name}`: string ∈ {{ {_format_enum(enum)} }}{suffix}."
    if "type" in prop:
        t = prop["type"]
        constraint = ""
        if prop.get("exclusiveMinimum") is not None:
            constraint = f" > {prop['exclusiveMinimum']}"
        elif prop.get("minimum") is not None:
            constraint = f" >= {prop['minimum']}"
        return f"- `{field_name}`: {t}{constraint}{suffix}."
    # oneOf sem enum (ex.: number | null)
    if "oneOf" in prop:
        types = [b.get("type", "?") for b in prop["oneOf"]]
        non_null = [t for t in types if t != "null"]
        constraint = ""
        for branch in prop["oneOf"]:
            if branch.get("exclusiveMinimum") is not None:
                constraint = f" > {branch['exclusiveMinimum']}"
        if non_null:
            return f"- `{field_name}`: {non_null[0]}{constraint}{suffix}."
    return f"- `{field_name}`: ?"


def _render_few_shot(example: dict) -> str:
    user_msg = example["userMessage"]
    payload_json = json.dumps(example["payload"], indent=2, ensure_ascii=False)
    return f"""\
## Few-shot

User: "{user_msg}"

Assistant (responde APENAS com o JSON abaixo, sem texto):

```
{payload_json}
```"""


def _render_domain_section(name: str, defn: dict) -> str:
    """Gera a seção do prompt para um componente de domínio."""
    description = defn.get("description", "")
    data_props: dict[str, Any] = defn["data"]["properties"]
    data_keys = list(data_props.keys())
    required_on_submit = defn.get("requiredOnSubmit", [])
    required_set = set(required_on_submit)

    lines = [f"# Componente de domínio: `{name}`"]
    if description:
        lines.append("")
        lines.append(description)

    lines.append("")
    lines.append("## Shape do payload")
    lines.append("")
    lines.append("```")
    lines.append(f'{{ "id": "<id>", "component": {{ "{name}": {{')
    lines.append('  "value": { "path": "/<path-do-sub-objeto>" }')
    if defn.get("props", {}).get("properties", {}).get("label"):
        lines.append('  // "label" opcional')
    # 3 fechas balanceando as 3 aberturas da linha do "Shape do payload":
    # - `}` da props do componente
    # - `}` do dict { "<Name>": {...} }
    # - `}` do envelope { "id", "component" }
    lines.append("} } }")
    lines.append("```")

    lines.append("")
    lines.append("## Sub-chaves canônicas")
    lines.append("")
    lines.append(
        f"Em `dataModelUpdate` deve haver `{{ \"<chave-do-path>\": {{ ... {len(data_keys)} sub-chaves ... }} }}`."
    )
    lines.append(f"Sub-chaves: {_format_enum(data_keys)}.")
    lines.append("")
    if required_on_submit:
        lines.append(
            "Required (não podem ficar em branco quando o médico submeter):"
        )
        lines.append(_format_enum(required_on_submit) + ".")
        lines.append("")

    lines.append("Tipos:")
    for key, prop in data_props.items():
        lines.append(_render_field_type(key, prop, optional=key not in required_set))

    examples = defn.get("examples", [])
    if examples:
        lines.append("")
        lines.append(_render_few_shot(examples[0]))

    return "\n".join(lines)


def _render_submission_format(catalog: dict) -> str:
    """Documenta o formato em que submissões chegam ao agent."""
    domain_with_data = [
        name for name, defn in catalog["components"].items() if "data" in defn
    ]
    body = """\
# Quando o médico submete o formulário

Você recebe na próxima mensagem do user algo como:

```
[Form submission] Surface 'anamnese-001':
- queixa_principal: ...
- idade: 58
```"""
    if domain_with_data:
        body += """

Para componentes de domínio o sub-objeto é expandido com indentação:

```
[Form submission] Surface 'rx-amox-1':
- prescription:
  - medication: Amoxicilina
  - dose: 500
  - doseUnit: mg
  - frequency: 3x ao dia (8/8h)
  - route: Oral
  - duration: 7
  - durationUnit: dias
```"""
    body += """

Use isso como contexto para a próxima resposta (texto resumindo / sugerindo
próximo passo, OU outro formulário, conforme apropriado).

## Edição de formulário anterior

Quando o médico pedir para ajustar dados já submetidos ("aumenta a duração
pra 10 dias"), gere outro componente do mesmo tipo (mesmo `surfaceId`
ou um novo) e injete em `dataModelUpdate` o sub-objeto anterior **com os
ajustes solicitados**. O renderer carrega o form pré-populado."""
    return body


def build_system_prompt(catalog: dict) -> str:
    """Monta o system prompt completo iterando o catálogo."""
    sections: list[str] = [
        _ROLE_HEADER,
        _WHEN_TEXT,
        _WHEN_A2UI,
        _render_payload_format(catalog["version"]),
        _render_component_types(catalog),
        _STRICT_RULES,
    ]
    # Seções por componente de domínio
    for name, defn in catalog["components"].items():
        if "data" in defn:
            sections.append(_render_domain_section(name, defn))
    sections.append(_render_submission_format(catalog))
    sections.append(_TONE)
    return "\n\n".join(sections)
