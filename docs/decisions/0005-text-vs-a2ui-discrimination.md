# 0005 — Discriminação texto vs A2UI no output da LLM

**Status**: aceito · 2026-04-27

## Contexto

A LLM pode responder com texto livre OU com um payload A2UI. O backend
precisa distinguir os dois casos antes de devolver ao frontend.

## Decisão

Heurística simples no `output_parser.py`:

1. Procurar bloco markdown ` ```json ... ``` `; se houver, usar o conteúdo.
2. Se não, e o output começa com `{`, considerar candidato.
3. Tentar `json.loads`.
4. Se parse OK + tem chave `a2ui_version` → validar via Pydantic.
5. Se parse OK mas sem `a2ui_version` → tratar como texto.
6. Se parse falha mas o candidato continha `a2ui_version` → erro
   (LLM estava tentando gerar A2UI e errou); 1 retry.
7. Caso contrário → texto livre.

## Consequências

**Positivas**

- Sem necessidade de ferramentas avançadas (function calling, structured
  output) — funciona em qualquer LLM.
- Robusto a quirks comuns: LLM envolver JSON em markdown ```json``` /
  ``` (com ou sem language tag); LLM escrever texto antes ou depois
  do JSON; LLM omitir markdown e mandar JSON no meio do texto.
  Esses três cenários são cobertos por `_extract_json_candidate` +
  `JSONDecoder.raw_decode`.

**Negativas**

- Heurístico — pode haver casos de borda (texto livre que comece com `{`
  e tenha `a2ui_version` em prosa). Mitigado pela combinação de checks.
- Sem garantia da LLM emitir A2UI quando deveria — depende do system
  prompt.

## Alternativas consideradas

- **OpenAI function calling / structured output**: a LLM declararia uma
  "function" `render_form` cujos parâmetros são o A2UI. Pró: garantia
  de schema. Contra: vincula a OpenAI/Azure (não funciona em qualquer
  provider). POC tenta ser provider-agnostic via LangChain.
- **Tag XML especial** (`<a2ui>...</a2ui>`): mais explícito, mas A2UI
  oficial é JSON; introduzir tag custom seria divergir do protocolo.
