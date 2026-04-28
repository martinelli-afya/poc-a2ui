# Agent design

## Anatomia

```
Histórico (Message[]) ─► _to_langchain_messages ─► [System, Human, AI, ...]
                                                            │
                                                            ▼
                                                       ChatOpenAI
                                                            │
                                                       (string output)
                                                            │
                                                            ▼
                                                  parse_llm_output
                                                            │
                                                ┌───────────┼───────────┐
                                              text         a2ui      ParseError
                                                            │           │
                                                            ▼           ▼
                                                        validar      retry x1
```

> A orquestração do retry (1 tentativa adicional quando A2UI vem inválido) vive em `app/api/chat.py:_process_llm_output`, NÃO em `agent/`. O agente é "burro" — só faz a chamada à LLM. A inteligência de retry é responsabilidade da camada de API.

## System prompt

Vive em `backend/app/agent/prompts.py:SYSTEM_PROMPT`. Versionado em
`docs/prompts/system-prompt-vN.md` para rastrear mudanças com motivação.

Princípios:

- **Regras de quando-usar-texto vs quando-gerar-form** explícitas.
- **Schema A2UI inline** para reduzir alucinação. Custa tokens; cabe.
- **Sem texto antes/depois do JSON**: a LLM tende a comentar a
  resposta ("Aqui está o formulário:"). Instruir explicitamente.
- **Action de submit serializada em prosa**: ver
  `serialize_action_message` em `prompts.py`.

## Tuning tips

- Se a LLM gera JSON com markdown wrapper apesar da instrução: o
  output_parser já trata. Se incomodar, reforçar a regra no prompt.
- Se a LLM responde texto quando deveria form: adicionar few-shot
  do caso problemático (próxima versão do prompt).
- Se a LLM esquece o `Button submit`: regra estrita no prompt está
  lá; reforçar com few-shot.
- Iterar sobre `OPENAI_MODEL=gpt-4o-mini` enquanto tuning, voltar para
  `gpt-4o` para demos.

## Não-objetivos

- **Tools/function calling**: o agente não chama ferramentas externas.
  Toda a interação é texto+form.
- **RAG**: sem base de conhecimento médica conectada. POC.
- **Streaming**: ver ADR 0006.
