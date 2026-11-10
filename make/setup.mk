.PHONY: env install data up down reset clean reset-databases build doctor shell logs

##@ Setup

env: ##! Create .env from .env.example, with generated secrets (does not replace an existing one)
	@if [ -f .env ]; then \
		echo ".env already exists: nothing to do"; \
	else \
		umask 077; \
		awk -v mysql="$$(openssl rand -hex 24)" -v mysql_root="$$(openssl rand -hex 24)" \
			-v mongo="$$(openssl rand -hex 24)" -v mongo_root="$$(openssl rand -hex 24)" \
			-v replica_key="$$(openssl rand -hex 256)" \
			'/^MYSQL_PASSWORD=$$/ {print $$0 mysql; next} \
			/^MYSQL_ROOT_PASSWORD=$$/ {print $$0 mysql_root; next} \
			/^MONGO_PASSWORD=$$/ {print $$0 mongo; next} \
			/^MONGO_ROOT_PASSWORD=$$/ {print $$0 mongo_root; next} \
			/^MONGO_REPLICA_KEY=$$/ {print $$0 replica_key; next} \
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
	$(COMPOSE) down

reset: ##! Delete the stack and the volumes
	$(COMPOSE) down --volumes --remove-orphans

clean: ##! Delete every run's records (manifests, results, code archives); keeps the data
	rm -rf data/manifests/* data/results/* data/code/*

reset-databases: ## Delete only MySQL and MongoDB with their data
	$(COMPOSE) rm --stop --force mysql mongo
	docker volume rm --force $(PROJECT)_mysql_data $(PROJECT)_mongo_data

build: ##! Build the client image (bench)
	$(COMPOSE) build bench

doctor: ## Check the connection to MySQL and MongoDB from the compose network
	$(BENCH) reldoc doctor $(ARGS)

shell: ## Open a shell in the bench container
	$(BENCH) bash

logs: ## Follow the stack logs
	$(COMPOSE) logs --follow
