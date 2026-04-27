.PHONY: install dev test clean help

help:           ## list targets
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "%-15s %s\n", $$1, $$2}'

install:        ## install backend and frontend deps
	cd backend && uv sync
	cd frontend && npm install

dev:            ## run backend (8000) and frontend (5173) in parallel
	(cd backend && uv run uvicorn app.main:app --reload --port 8000) & \
	(cd frontend && npm run dev) & \
	wait

test:           ## run backend and frontend tests
	cd backend && uv run pytest
	cd frontend && npm test -- --run

clean:          ## remove venvs, node_modules, build/cache artifacts
	rm -rf backend/.venv backend/__pycache__ backend/.pytest_cache backend/.ruff_cache \
	       frontend/node_modules frontend/dist frontend/.vite
