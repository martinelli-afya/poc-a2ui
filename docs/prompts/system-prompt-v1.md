# System prompt v1 — 2026-04-27

Cópia humana do prompt vivo em `backend/app/agent/prompts.py`.
Ao alterar, criar v2.md.

## Diff vs v0

- v1 é a primeira versão.

## Decisões de design

- **Linguagem em português, tom direto**: usuário-alvo é médico
  brasileiro. Sem floreios.
- **Persona não-evidenciada**: instruído a não dizer "como assistente,
  eu...". Médicos preferem respostas funcionais.
- **Quando texto vs form**: regras explícitas para evitar a LLM gerar
  form quando uma resposta de texto resolve.
- **Schema A2UI inline**: o prompt inclui o schema completo do subset
  para reduzir alucinação de campos. Custo: prompt maior (~600 tokens).
- **Submissão de form serializada como prosa**: a LLM raciocina melhor
  sobre "queixa: dor torácica" do que sobre `{"queixa":"dor torácica"}`.

## A copiar para v2 quando iterar

- [ ] Adicionar 2 few-shots (uma anamnese boa, uma prescrição boa).
- [ ] Adicionar regra "se médico mencionar paciente <X anos, considere ..."
      conforme casos surgirem em testes manuais.
