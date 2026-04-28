# Frontend — POC Richform

React + Vite + TypeScript + Tailwind 4 + shadcn-ui.

## Rodar

```bash
cp .env.example .env  # ajuste VITE_API_URL se backend não estiver em :8000
npm install
npm run dev
# abre http://localhost:5173
```

## Estrutura

- `src/main.tsx`, `src/App.tsx` — bootstrap.
- `src/chat/` — UI do chat (ChatPage, MessageBubble, useChat).
- `src/a2ui/` — biblioteca interna A2UI: types, Renderer, FormState, catalog, widgets.
- `src/components/ui/` — primitivos shadcn (gerados).
- `src/api/client.ts` — cliente HTTP do backend.
- `src/lib/utils.ts` — utilitários (cn).

## Variáveis de ambiente

- `VITE_API_URL` — URL do backend. Default `http://localhost:8000`.

## Testes

```bash
npm test            # vitest watch
npm test -- --run   # vitest one-shot
```
