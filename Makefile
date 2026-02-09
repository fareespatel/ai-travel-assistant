.PHONY: help up down seed test clean

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-15s\033[0m %s\n", $$1, $$2}'

up: ## Start all services (MongoDB + Ollama + Backend + Frontend)
	@test -f .env || cp .env.example .env
	@echo "Building and starting services..."
	@docker compose up -d --build
	@echo "Waiting for Ollama to be ready..."
	@until docker compose exec ollama ollama list >/dev/null 2>&1; do \
		sleep 2; \
		echo "  still waiting..."; \
	done
	@echo "Pulling Llama model (this may take a few minutes on first run)..."
	#@docker compose exec ollama ollama pull qwen2.5:7b
	@docker compose exec ollama ollama pull mistral:7b
	@docker compose exec ollama ollama pull qwen3:8b
	@echo ""
	@echo "==================================="
	@echo "  All services are ready!"
	@echo "==================================="
	@echo "  Frontend: http://localhost:5173"
	@echo "  Backend:  http://localhost:8000"
	@echo "  API Docs: http://localhost:8000/docs"
	@echo "  Langfuse: http://localhost:3001"
	@echo "  MongoDB:  mongodb://localhost:27017"
	@echo "==================================="

down: ## Stop all services
	docker compose down

seed: ## Re-seed the database (drop and re-insert seed data)
	@docker compose exec -T backend python -c "$$SEED_SCRIPT"

define SEED_SCRIPT
import asyncio
from app.db.mongodb import connect_db, close_db, get_database
from app.db.seed import seed_database
async def run():
    await connect_db()
    db = get_database()
    await db.users.delete_many({})
    await db.policies.delete_many({})
    await seed_database()
    await close_db()
    print("Database re-seeded.")
asyncio.run(run())
endef
export SEED_SCRIPT

test: ## Run tests in Docker (requires MongoDB)
	docker compose exec backend python -m pytest tests/ -v --tb=short

clean: ## Remove caches and temp files
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	rm -rf uploads/*.pdf 2>/dev/null || true
