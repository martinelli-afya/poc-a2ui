# System Prompt v2 (2026-04-29)

> Cópia humana do prompt definido em `backend/app/agent/prompts.py`.
> A constante real é gerada em runtime interpolando listas controladas
> de `backend/app/a2ui/components/prescription.py`. Esta cópia mostra
> o resultado renderizado como referência de revisão.

## Mudanças relativas à v1

- Acrescentado `Prescription` à lista de component types.
- Nova seção "Componente de domínio: `Prescription`" descrevendo:
  - Quando usar.
  - Shape do payload (forma D — base path único + sub-chaves canônicas).
  - Sub-chaves canônicas e tipos.
  - Listas controladas (frequência, via, unidades) interpoladas das
    constantes do backend.
  - Required vs opcional.
  - Padrão pré-populado vs vazio.
- Few-shot completo (prescrição de amoxicilina).
- Seção sobre serialização do submit ajustada para incluir o formato
  hierárquico de sub-objetos.
- Nova subseção "Edição de prescrição anterior" explicando como
  retomar pré-populando o sub-objeto.

## Critérios de aceite (informais)

- Modelos GPT-4o / Claude 3.5+ devem produzir o few-shot da prescrição
  com >= 95% de fidelidade ao schema.
- Modelos pequenos (Gemma 4B etc.) provavelmente continuam errando —
  ativam o caminho de retry, e em fallback retornam texto.

## Próximos passos prováveis (v3)

- RAG sobre formulário-padrão da clínica (anamnese e prescrição).
- Tuning de tom (mais conciso pós-submission).
- Avaliar se a interpolação das listas no prompt deve virar tool-call
  no protocolo Anthropic/OpenAI tools (separar dado de instrução).
