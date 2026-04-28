# 0007 — Erros viram bolhas de chat, não modais ou toasts

**Status**: aceito · 2026-04-27

## Contexto

Quando algo falha (LLM caiu, JSON inválido, timeout), há várias formas
de comunicar ao usuário: modal bloqueante, toast notification, banner
no topo da página, ou mensagem inline na conversa.

## Decisão

Erros viram **mensagens da própria conversa** (do "assistente"), no mesmo
fluxo visual de qualquer outra resposta. Frontend recebe e renderiza
como uma `MessageBubble` comum (com talvez cor diferente para `is_error`).

HTTP **sempre 200** quando o problema é de domínio (LLM falhou ou JSON
quebrado). 4xx/5xx só para falhas de transporte/auth/sistema.

## Consequências

**Positivas**

- Mantém contexto: o médico vê histórico + erro + pode reformular sem
  perder lugar.
- Modal interrompe; chat não.
- Cliente trata um único shape (`{type, content}`).

**Negativas**

- Erros de transporte (rede caiu) ainda precisam de UX separada
  (botão "tentar de novo" inline na bolha do user).

## Alternativas consideradas

- **Modal**: rejeitado por interromper fluxo conversacional.
- **Toast**: rejeitado porque some — médico pode não ver e ficar
  esperando resposta.
- **HTTP 5xx em erros de domínio**: rejeitado porque cliente teria
  que codar ramificações para "200 mas o conteúdo é erro" vs "5xx";
  unificar é mais simples.
