# 0003 — Subset A2UI v0.8 com 9 componentes

**Status**: aceito · 2026-04-27

## Contexto

O A2UI v0.8 oficial possui dezenas de componentes (Image, Card, Tabs,
Slider, List dinâmico etc.) e features avançadas (data binding com
JSON pointer aninhado, dataModelUpdate parcial, ações com parâmetros
estruturados). Implementar tudo é projeto de meses, não POC.

## Decisão

Usar um subset com 9 component types: `Column`, `Text`, `TextField`,
`NumberInput`, `Select`, `RadioGroup`, `Checkbox`, `DateTimeInput`,
`Button`. Versão fixada como `"0.8"` no envelope.

Catálogo é fonte única em `backend/app/a2ui/catalog.py` e espelhado
em `frontend/src/a2ui/catalog.tsx`. Os dois precisam estar em sincronia.

## Consequências

**Positivas**

- Cobre 95% de formulários clínicos planos (anamnese, prescrição, exame).
- Schema Pydantic + renderer cabem em <500 linhas cada.
- Adicionar widget = arquivo no front + entrada no catálogo + 1 teste.

**Negativas**

- Espelhar o catálogo em duas linguagens é manual. Possível drift entre
  backend e frontend.
- Sem layouts complexos (Row, Grid). Formulários são empilhados.

## Alternativas consideradas

- **A2UI v0.9 (draft)**: instável, sujeito a mudanças quebradoras
  enquanto especificação está em draft.
- **Schema próprio inspirado em A2UI mas simplificado**: rejeitado —
  defeita o objetivo educativo (aprender A2UI de verdade).
- **Gerar TS types do Pydantic** (datamodel-code-generator): excelente
  para evitar drift, mas adiciona ferramenta extra. Reavaliar quando
  o catálogo crescer.

## Mitigação do drift catálogo backend↔frontend

- Lista canonical de strings em ambos os arquivos.
- Teste no front (`catalog.test.tsx`) garante que cada string do catálogo
  tem componente registrado.
- Code review: PR que mexe num lado deve mexer no outro.
