# 0001 — Estrutura monorepo: duas pastas + Makefile

**Status**: aceito · 2026-04-27

## Contexto

Precisamos coordenar um backend Python e um frontend TypeScript em um
único repositório para um POC. Existem ferramentas como turborepo, nx,
e pnpm workspaces que automatizam orquestração de monorepos.

## Decisão

Usar duas pastas top-level (`backend/`, `frontend/`) com gerenciadores
nativos de cada ecossistema (`uv` para Python, `npm` para Node), e um
`Makefile` na raiz para comandos cross-stack (`make install`, `make dev`,
`make test`).

## Consequências

**Positivas**

- Cada subprojeto usa idiomáticamente sua própria toolchain.
- Sem dependências de runtime adicional (turborepo etc.) para um POC.
- `make` é universal em macOS/Linux/WSL e auto-documentado (`make help`).

**Negativas**

- Sem cache cross-stack (não problema em POC).
- Sem `pnpm`/`workspaces` significa que se o frontend virar multi-package,
  precisaremos reavaliar.

## Alternativas consideradas

- **Turborepo / nx**: overkill para 2 subprojetos heterogêneos (Python+TS).
  Esses tools brilham em monorepos JS-puros.
- **pnpm workspaces**: idem — não cobre Python.
- **Docker compose orquestrando dev**: adiciona Docker como dependência
  obrigatória, atrito desnecessário no POC.
