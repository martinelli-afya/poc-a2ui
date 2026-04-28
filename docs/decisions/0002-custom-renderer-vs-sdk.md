# 0002 — Renderer A2UI próprio em vez da SDK oficial Google

**Status**: aceito · 2026-04-27

## Contexto

A Google publica SDKs oficiais para A2UI (Lit, Angular, React, Flutter,
Compose etc.). Usar a SDK React seria o caminho rápido e "production":
componentes prontos, atualizações automáticas com a evolução do
protocolo, theming pronto.

**Versão alvo**: A2UI v0.8 (Public Preview, baseline 2026-04-27).

## Decisão

Implementar renderer próprio. ~250 linhas, mapeando 9 tipos do v0.8
para componentes shadcn-ui que controlamos.

## Consequências

**Positivas**

- **Objetivo educativo**: o POC existe para aprender A2UI. Esconder a
  mecânica em uma SDK derrota a finalidade.
- Visual e comportamento 100% no nosso controle (theming, validação,
  comportamento de erros).
- Menor surface area de bugs vindas de uma dep externa em fase Public Preview.

**Negativas**

- Não acompanha automaticamente atualizações do v0.8 → v0.9 → v1.0.
- Reescrever quando o protocolo mudar (provavelmente pequeno; subset é raso).

## Alternativas consideradas

- **SDK oficial Google**: rejeitada por escopo educativo.
- **Híbrido (SDK + customização)**: rejeitado — complica sem ganho real
  para 9 widgets.
