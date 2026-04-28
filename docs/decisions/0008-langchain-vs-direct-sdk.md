# 0008 — LangChain em vez de openai-python direto

**Status**: aceito · 2026-04-27

## Contexto

Para chamar a OpenAI temos duas escolhas no Python: o SDK oficial
`openai` ou um framework de orquestração como `langchain`.

## Decisão

`langchain-openai` (`ChatOpenAI`).

## Consequências

**Positivas**

- Abstração de mensagens (`SystemMessage`, `HumanMessage`,
  `AIMessage`) já idiomática para o que precisamos.
- Trocar provider (Anthropic, Gemini) = trocar uma linha; o resto
  do `graph.py` permanece.
- Caminho natural para adicionar tools/function-calling/RAG depois,
  caso o POC evolua.
- Comunidade grande, docs e exemplos abundantes — bom para aprendizado.

**Negativas**

- Mais uma camada de abstração, mais peso na install.
- LangChain mexe sua API com frequência (v0.x → v0.x). Lock em
  `^0.3` para o POC.

## Alternativas consideradas

- **`openai` puro**: zero abstração extra, mas teríamos que escrever
  conversão de mensagens, gerência de exceptions, suporte a base_url
  para Azure manualmente. Sem ganho real para um POC pequeno.
- **LlamaIndex**: focado em RAG; overkill aqui.
- **Vercel AI SDK no backend Python**: existe portage parcial, ainda
  imaturo em Python (forte em TS).
