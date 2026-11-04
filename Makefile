.DEFAULT_GOAL := help
.PHONY: help env install up down reset build doctor shell logs data data-check rebuild etl transform load verify sql bench-indexes bench-improvements bench-concurrency time storage plans indexes optimize rebuild-optimized format check coverage test-integration ci paper up-redis up-obs down-obs bench-ingest bench-thresholds bench-index-builds settle lost-update preflight sample-check measure-all measure-scale measure-drift measure-durability measure-bulk-load measure-level measure-mix measure-seed campaign

# The native engine, even if Docker Desktop made itself the default: its VM would skew results.
export DOCKER_CONTEXT ?= default
COMPOSE := docker compose
LATEX_IMAGE := texlive/texlive:TL2025-historic
# What identifies the code behind every result, without git: a hash of every file that matters.
export RELDOC_CODE_VERSION := $(shell scripts/code_version.sh)
export BENCH_UID := $(shell id -u)
export BENCH_GID := $(shell id -g)
BENCH := $(COMPOSE) run --rm bench
# Without PARALLEL it runs sequentially. With PARALLEL=N, it uses N workers.
PARALLEL_FLAG := $(if $(PARALLEL),--parallel $(PARALLEL))

help: ## List the commands
	@awk 'BEGIN {FS = ":.*## "} /^##@ / {printf "\n%s\n", substr($$0, 5)} /^[a-zA-Z_-]+:.*## / {printf "  %-20s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

##@ Environment

env: ## Create .env from .env.example, with generated secrets (does not replace an existing one)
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

install: ## Install the local dependencies and generate uv.lock
	uv sync --all-groups

up: ## Start MySQL and MongoDB and wait for the healthchecks
	$(COMPOSE) up --detach --wait mysql mongo

down: ## Stop the stack, keep the volumes
	$(COMPOSE) --profile observability --profile extras down

reset: ## Delete the stack and the volumes
	$(COMPOSE) --profile observability --profile extras down --volumes --remove-orphans

build: ## Build the client image (bench)
	$(COMPOSE) build bench

doctor: ## Check the connection to MySQL and MongoDB from the compose network (ARGS=--redis adds the extra cache)
	$(BENCH) reldoc doctor $(ARGS)

shell: ## Open a shell in the bench container
	$(BENCH) bash

logs: ## Follow the stack logs
	$(COMPOSE) logs --follow

##@ Data: ETL and verification

data: ## Download the movies and the GeoNames cities from Kaggle (needs ~/.kaggle) and check the hashes
	uvx kaggle datasets download -d rounakbanik/the-movies-dataset -p data/raw --unzip
	uvx kaggle datasets download -d marcobics/world-cities-database -p data/raw --unzip
	$(MAKE) data-check

data-check: ## Check that the CSVs are exactly the ones used in the project
	cd data/raw && if command -v sha256sum >/dev/null; then sha256sum -c ../raw.sha256; \
	else shasum -a 256 -c ../raw.sha256; fi

rebuild: ## Delete everything and recreate from scratch: stack, Parquet, both loads, verification
	$(MAKE) reset up build
	$(BENCH) reldoc etl $(PARALLEL_FLAG)
	$(MAKE) verify

etl: ## Run the full pipeline: Parquet and load into both DBs (PARALLEL=n to parallelize)
	$(BENCH) reldoc etl $(PARALLEL_FLAG)

transform: ## Only produce the Parquet for the chosen level (PARALLEL=n to parallelize)
	$(BENCH) reldoc etl --stage transform $(PARALLEL_FLAG)

load: ## Only load the existing Parquet (ROUNDS=n to repeat, PARALLEL=n to parallelize)
	$(BENCH) reldoc etl --stage load --rounds $(or $(ROUNDS),1) $(PARALLEL_FLAG)

verify: ## Compare the contents of the two DBs
	$(BENCH) reldoc verify

sql: ## Generates sql/schema.sql from the tables in the code
	mkdir -p sql
	$(BENCH) reldoc schema-sql > sql/schema.sql

##@ Workload and measurements

time: ## The time of each query and write in both databases; ARGS="--optimized --detailed"
	$(BENCH) reldoc time $(ARGS)

bench-indexes: ## Measures each index group, adding them one at a time
	$(BENCH) reldoc bench-indexes $(ARGS)

bench-improvements: ## Measures the query and schema improvements
	$(BENCH) reldoc bench-improvements $(ARGS)

bench-concurrency: ## Measures concurrent clients against both databases
	$(COMPOSE) run --rm --use-aliases bench reldoc bench-concurrency $(ARGS)

storage: ## Saves how much space data and indexes take, with ARGS="--label baseline"
	$(BENCH) reldoc storage $(ARGS)

plans: ## Saves the execution plans of R1 to R9, with ARGS="--label baseline"
	$(BENCH) reldoc plans $(ARGS)

indexes: ## Leaves exactly these index groups in place, with ARGS="--groups 1 2"
	$(BENCH) reldoc indexes $(ARGS)

optimize: ## Applies the final indexes and improvements, or removes them with ARGS=--off
	$(BENCH) reldoc optimize $(ARGS)

rebuild-optimized: ## Rebuild from scratch, with the final physical design
	$(MAKE) rebuild optimize

##@ Quality

format: ## Format and apply automatic fixes
	uv run ruff format
	uv run ruff check --fix

check: ## ruff format --check + ruff check + mypy --strict + architecture rules + pytest (no integration)
	uv run ruff format --check
	uv run ruff check
	uv run mypy
	uv run lint-imports
	uv run pytest -m "not integration"

coverage: ## Unit tests with a coverage report: to see what is not tested, not to chase a number
	uv run pytest -m "not integration" --cov=reldoc --cov-report=term-missing

test-integration: ## Integration tests inside bench, with the stack up
	$(BENCH) pytest -m integration

ci: ## Everything before a push or a final measurement, with the stack up: stops at the first failure
	$(MAKE) check
	$(MAKE) test-integration
	$(MAKE) verify

##@ Report

paper: ## Compiles the report to report/report.pdf
	docker run --rm --volume "$(CURDIR)/report:/report" --workdir /report $(LATEX_IMAGE) latexmk -pdf -interaction=nonstopmode report.tex

##@ Extras: beyond the assignment

up-redis: ## Start the Redis cache, planned and never part of the comparison
	$(COMPOSE) up --detach --wait redis

up-obs: ## Start Prometheus and Grafana (http://localhost:3000)
	$(COMPOSE) --profile observability up --detach

down-obs: ## Stop only the monitoring, as official measurements require
	$(COMPOSE) --profile observability stop prometheus grafana mysqld-exporter mongodb-exporter cadvisor

bench-ingest: ## Measure ingestion, with sequential and parallel interleaved and a warmup
	$(BENCH) reldoc bench-ingest $(ARGS)

bench-thresholds: ## Sweep cutoff, grain and batch size, and report the ones with the lowest median
	$(BENCH) reldoc bench-thresholds $(ARGS)

bench-index-builds: ## How long each index group takes to build, from nothing
	$(BENCH) reldoc bench-index-builds $(ARGS)

settle: ## Runs the mixed workload on both databases after a load, not counted
	$(COMPOSE) run --rm --use-aliases bench reldoc settle $(ARGS)

lost-update: ## Demonstrates the lost update, with no transaction, in both databases
	$(BENCH) reldoc lost-update

preflight: ## Checks everything that would spoil an official measurement
	$(BENCH) reldoc preflight $(ARGS)

sample-check: ## The 100k sample drawn with several seeds against the population; SEEDS="1 2 3"
	$(BENCH) reldoc sample-check $(if $(SEEDS),--seeds $(SEEDS))

measure-all: ## The whole final measurement, resumable: run it again to continue
	bash scripts/extras/final_measurement.sh

measure-scale: ## Only the final design on 2, 1 and 4 cores, resumable
	bash scripts/extras/final_measurement.sh scale

measure-drift: ## The same cell after a fresh load and after a restart: settling and cold cache
	bash scripts/extras/experiments.sh drift

measure-durability: ## Only writes, with each layer of durability off in turn
	bash scripts/extras/experiments.sh durability

measure-bulk-load: ## The MySQL load as is, with its checks off, and with its keys added at the end
	bash scripts/extras/experiments.sh bulk-load

measure-level: ## A larger level, only what depends on the data: LEVEL=1m|10m|full
	bash scripts/extras/level_measurement.sh $(LEVEL)

measure-mix: ## Only the mixed workload and R4, after a change to the mix: LEVEL=100k|1m|10m|full
	bash scripts/extras/mixed_measurement.sh $(LEVEL)

measure-seed: ## The main 100k results with another sample seed: SEED=7
	bash scripts/extras/seed_measurement.sh $(SEED)

campaign: ## The whole campaign from nothing: 100k (all of it), then 1m, 10m and full; LEVELS="100k 1m" to choose
	LEVELS="$(or $(LEVELS),100k 1m 10m full)" bash scripts/extras/campaign.sh
