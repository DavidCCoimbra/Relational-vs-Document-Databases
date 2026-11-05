.DEFAULT_GOAL := help
.PHONY: clean reset-databases help help-all summary figures ui ui-down level-0 level-1 level-2 level-3 level-4 level-5 level-6 level-full env install up down reset build doctor shell logs data data-check rebuild transform load verify sql bench-indexes bench-improvements bench-concurrency time answers storage plans optimize rebuild-optimized format check coverage test-integration paper up-redis up-obs down-obs bench-ingest bench-thresholds bench-index-builds settle lost-update preflight cpu-quiet cpu-restore cpu-check

# The native engine, even if Docker Desktop made itself the default: its VM would skew results.
export DOCKER_CONTEXT ?= default
COMPOSE := docker compose
PROJECT := reldoc-movies
LATEX_IMAGE := texlive/texlive:TL2025-historic
# What identifies the code behind every result, without git: a hash of every file that matters.
export RELDOC_CODE_VERSION := $(shell scripts/code_version.sh)
export BENCH_UID := $(shell id -u)
export BENCH_GID := $(shell id -g)
BENCH := $(COMPOSE) run --rm bench

help: ##! The essential commands; `make help-all` lists every one
	@awk 'BEGIN {FS = ":.*##! "} /^##@ / {section = substr($$0, 5); shown = 0} \
		/^[a-zA-Z0-9_-]+:.*##! / {if (!shown) {printf "\n%s\n", section; shown = 1} \
		printf "  %-20s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

help-all: ##! Every command, by section
	@awk 'BEGIN {FS = ":.*##!? "} /^##@ / {printf "\n%s\n", substr($$0, 5)} \
		/^[a-zA-Z0-9_-]+:.*##!? / {printf "  %-20s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

##@ Run, in order: every run is a new session; one that stopped halfway resumes (FRESH=1 starts over)

level-0: ##! The assignment, fastest (~4 min): build, verify, time reads and writes, optimize, again
	FRESH=$(FRESH) RUNS=$(RUNS) bash scripts/run.sh 0 $(if $(MONITORING),--monitoring)

level-1: ##! Class, minutes: build, verify, compare answers, time every query and write, optimize, again (MONITORING=1 to watch)
	FRESH=$(FRESH) RUNS=$(RUNS) bash scripts/run.sh 1 $(if $(MONITORING),--monitoring)

level-2: ##! Assignment, ~1 h: plans, storage, concurrency, write cost, before and after (MONITORING=1 to watch)
	FRESH=$(FRESH) RUNS=$(RUNS) bash scripts/run.sh 2 $(if $(MONITORING),--monitoring)

level-3: ##! Fair method, Linux: a quiet machine, settling, more blocks, database CPU, lost update
	FRESH=$(FRESH) RUNS=$(RUNS) bash scripts/run.sh 3 $(if $(MONITORING),--monitoring)

level-4: ##! Each engine at its best, Linux: batch sizes, parallel and bulk loads, index builds
	FRESH=$(FRESH) RUNS=$(RUNS) bash scripts/run.sh 4 $(if $(MONITORING),--monitoring)

level-5: ##! Robustness, Linux: another sample seed, drift and cold cache, durability, cores, network
	FRESH=$(FRESH) RUNS=$(RUNS) bash scripts/run.sh 5 $(if $(MONITORING),--monitoring)

level-6: ##! Scale, Linux: the fair method at 1M, 10M and full
	FRESH=$(FRESH) RUNS=$(RUNS) bash scripts/run.sh 6 $(if $(MONITORING),--monitoring)

level-full: ##! Every level, 1 to 6, one after the other (MAX=5 stops at 5; 3 to 6 need Linux); resumes
	FRESH=$(FRESH) MAX=$(MAX) RUNS=$(RUNS) bash scripts/run_full.sh

summary: ##! The latest results as tables, also saved as Markdown in data/results
	$(BENCH) reldoc summary $(ARGS)

figures: ##! The report's figures from the latest results, as PDF and PNG in data/results
	$(BENCH) reldoc figures $(ARGS)

ui: ##! Every session's results in a browser app, to read and compare (http://localhost:8501)
	$(COMPOSE) --profile ui up --detach --build ui
	@echo "results app at http://localhost:$${UI_HOST_PORT:-8501} (make ui-down to stop)"

ui-down: ## Stop the results app
	$(COMPOSE) --profile ui stop ui

##@ Setup

env: ##! Create .env from .env.example, with generated secrets (does not replace an existing one)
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

install: ##! Install the local dependencies and generate uv.lock
	uv sync --all-groups

# The Kaggle CLI needs `six` but does not declare it, so uvx adds it.
KAGGLE := uvx --with six kaggle

data: ##! Download the movies and the world cities from Kaggle (README: "Getting the data") and check the hashes
	@if [ ! -f "$$HOME/.kaggle/kaggle.json" ] && [ ! -f "$$HOME/.kaggle/access_token" ] \
		&& [ -z "$$KAGGLE_API_TOKEN" ] && [ -z "$$KAGGLE_KEY" ]; then \
		echo "No Kaggle credentials: see \"Getting the data\" in the README"; exit 1; fi
	mkdir -p data/raw
	$(KAGGLE) datasets download -d rounakbanik/the-movies-dataset -p data/raw --unzip
	$(KAGGLE) datasets download -d marcobics/world-cities-database -p data/raw --unzip
	$(MAKE) data-check

up: ##! Start MySQL and MongoDB and wait for the healthchecks
	$(COMPOSE) up --detach --wait mysql mongo

down: ##! Stop the stack, keep the volumes
	$(COMPOSE) --profile observability --profile extras --profile ui down

reset: ##! Delete the stack and the volumes
	$(COMPOSE) --profile observability --profile extras --profile ui down --volumes --remove-orphans

clean: ##! Delete every run's records (manifests, results, code archives, logs); keeps the data
	rm -rf data/manifests/* data/results/* data/code/* logs/*

reset-databases: ## Delete only MySQL and MongoDB with their data; the monitoring keeps running
	$(COMPOSE) rm --stop --force mysql mongo
	docker volume rm --force $(PROJECT)_mysql_data $(PROJECT)_mongo_data

build: ##! Build the client image (bench)
	$(COMPOSE) build bench

doctor: ## Check the connection to MySQL and MongoDB from the compose network (ARGS=--redis adds the extra cache)
	$(BENCH) reldoc doctor $(ARGS)

shell: ## Open a shell in the bench container
	$(BENCH) bash

logs: ## Follow the stack logs
	$(COMPOSE) logs --follow

##@ Data: ETL and verification

data-check: ## Check that the CSVs are exactly the ones used in the project
	cd data/raw && if command -v sha256sum >/dev/null; then sha256sum -c ../raw.sha256; \
	else shasum -a 256 -c ../raw.sha256; fi

rebuild: ## Recreate both databases from scratch: empty databases, Parquet, both loads, verification
	$(MAKE) reset-databases up build
	$(BENCH) reldoc etl
	$(MAKE) verify

transform: ## Only produce the Parquet for the chosen level
	$(BENCH) reldoc etl --stage transform

load: ## Only load the existing Parquet (ROUNDS=n to repeat)
	$(BENCH) reldoc etl --stage load --rounds $(or $(ROUNDS),1)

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

answers: ## Each query once in both databases, the answers compared; ARGS="--optimized"
	$(BENCH) reldoc answers $(ARGS)

plans: ## Saves the execution plans of R1 to R9, with ARGS="--label baseline"
	$(BENCH) reldoc plans $(ARGS)

optimize: ## Applies the final indexes and improvements, or removes them with ARGS=--off
	$(BENCH) reldoc optimize $(ARGS)

rebuild-optimized: ## Rebuild from scratch, with the final physical design
	$(MAKE) rebuild optimize

##@ Quality

format: ##! Format and apply automatic fixes
	uv run ruff format
	uv run ruff check --fix

check: ##! ruff format --check + ruff check + mypy --strict + architecture rules + pytest (no integration)
	uv run ruff format --check
	uv run ruff check
	uv run mypy
	uv run lint-imports
	uv run pytest -m "not integration"

coverage: ## Unit tests with a coverage report: to see what is not tested, not to chase a number
	uv run pytest -m "not integration" --cov=reldoc --cov-report=term-missing

test-integration: ## Integration tests inside bench, with the stack up
	$(BENCH) pytest -m integration

##@ Report

paper: ## Compiles the report to report/report.pdf
	docker run --rm --volume "$(CURDIR)/report:/report" --workdir /report $(LATEX_IMAGE) latexmk -pdf -interaction=nonstopmode report.tex

##@ Extras: beyond the assignment

up-redis: ## Start the Redis cache, planned and never part of the comparison
	$(COMPOSE) up --detach --wait redis

up-obs: ## Start Prometheus and Grafana (http://localhost:3000)
	$(COMPOSE) --profile observability up --detach

down-obs: ## Stop only the monitoring, as official measurements require
	$(COMPOSE) --profile observability stop prometheus grafana pushgateway jaeger mysqld-exporter mongodb-exporter cadvisor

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

cpu-quiet: ## Linux, sudo: SMT off, turbo off, performance governor (what preflight expects) until reboot
	bash scripts/extras/quiet_cpu.sh quiet

cpu-check: ## Linux: every CPU must give the same answer, alone and under load (a degraded core shows)
	python3 scripts/extras/cpu_check.py $(ARGS)

cpu-restore: ## Linux, sudo: SMT, turbo and the default governor back
	bash scripts/extras/quiet_cpu.sh restore

preflight: ## Checks everything that would spoil an official measurement
	$(BENCH) reldoc preflight $(ARGS)

