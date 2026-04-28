# 0006 — Sem streaming no POC (request/response síncrono)

**Status**: aceito · 2026-04-27

## Contexto

LLMs modernas suportam streaming (SSE / WebSocket) de tokens conforme
geram, melhorando UX percebida. Implementar streaming exige:
endpoint SSE no backend, parser incremental no frontend, e renderer
A2UI capaz de consumir um payload parcial.

## Decisão

Request/response síncrono. Cliente espera o output completo da LLM.

## Consequências

**Positivas**

- Backend e frontend triviais.
- A2UI é validável só quando completo — alinhado com modo síncrono.
- Sem complexidade de buffering / partial JSON parsing no front.

**Negativas**

- UX percebida pior em respostas longas (sem feedback de progresso).
- Demo fica menos "showy" comparado a chats com streaming.

## Alternativas consideradas

- **Streaming SSE**: descartado por escopo. Reavaliar pós-POC se
  produto evoluir.
- **Streaming só para texto, batch para A2UI**: meio-termo razoável,
  mas duplica caminhos. Volta na lista pós-POC.
