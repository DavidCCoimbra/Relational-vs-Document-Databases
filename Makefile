.PHONY: env up down doctor install format check

COMPOSE := docker compose
BENCH := $(COMPOSE) run --rm bench

env:
	@if [ -f .env ]; then \
		echo ".env already exists: nothing to do"; \
	else \
		umask 077; \
		awk -v mysql="$$(openssl rand -hex 24)" -v mysql_root="$$(openssl rand -hex 24)" \
			-v mongo="$$(openssl rand -hex 24)" -v mongo_root="$$(openssl rand -hex 24)" \
			-v replica_key="$$(openssl rand -hex 256)" -v redis="$$(openssl rand -hex 24)" \
			-v exporter="$$(openssl rand -hex 24)" -v grafana="$$(openssl rand -hex 24)" \
			'/^MYSQL_PASSWORD=$$/ {print $$0 mysql; next} \
			/^MYSQL_ROOT_PASSWORD=$$/ {print $$0 mysql_root; next} \
			/^MONGO_PASSWORD=$$/ {print $$0 mongo; next} \
			/^MONGO_ROOT_PASSWORD=$$/ {print $$0 mongo_root; next} \
			/^MONGO_REPLICA_KEY=$$/ {print $$0 replica_key; next} \
			/^REDIS_PASSWORD=$$/ {print $$0 redis; next} \
			/^EXPORTER_PASSWORD=$$/ {print $$0 exporter; next} \
			/^GRAFANA_PASSWORD=$$/ {print $$0 grafana; next} \
			{print}' .env.example > .env; \
		echo ".env created with generated secrets"; \
	fi

up:
	$(COMPOSE) up --detach --wait mysql mongo redis

down:
	$(COMPOSE) --profile observability down

build:
	$(COMPOSE) build bench

doctor:
	$(BENCH) reldoc doctor

install:
	uv sync --all-groups

format:
	uv run ruff format
	uv run ruff check --fix

check:
	uv run ruff format --check
	uv run ruff check
	uv run mypy
	uv run lint-imports
	uv run pytest -m "not integration"
