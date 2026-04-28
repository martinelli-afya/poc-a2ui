# 0004 — Sessões em memória (sem DB)

**Status**: aceito · 2026-04-27

## Contexto

O agente é multi-turno: cada sessão precisa de um histórico de
mensagens para contextualizar a próxima call à LLM. Opções:
DB (SQLite/Postgres), Redis, ou dict em memória.

## Decisão

Dict em memória keyed por `session_id`, encapsulado em
`InMemorySessionStore` com interface mínima (`get`, `append`).
A instância vive em `app.state.store` (criada por `create_app()`), em vez de variável de módulo, para que cada `TestClient(create_app())` em testes obtenha um store independente.

## Consequências

**Positivas**

- Zero dependências extras.
- Testes diretos sem fixture de banco.
- Interface trocável: substituir por Redis = trocar a classe.

**Negativas**

- Restart do servidor = todas as sessões perdidas.
- Sem TTL: se o servidor rodar muito, dict cresce indefinidamente.
- Não escala horizontalmente (não há sticky sessions).

Para um POC todas as desvantagens são aceitáveis.

## Alternativas consideradas

- **SQLite**: mínima, mas adiciona migrations e setup de ORM/SQL.
- **Redis**: ótimo para produção, exige Redis rodando localmente.
- **LangChain memory abstrato**: leak da abstração — preferimos
  controlar nós mesmos a serialização do histórico para o prompt.
