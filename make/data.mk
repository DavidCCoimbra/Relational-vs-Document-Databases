.PHONY: data-check rebuild transform load verify sql

##@ Data: ETL and verification

data-check: ## Check that the CSVs are exactly the ones used in the project
	cd data/raw && if command -v sha256sum >/dev/null; then sha256sum -c ../raw.sha256; \
	else shasum -a 256 -c ../raw.sha256; fi

rebuild: ## Recreate both databases from scratch: empty databases, Parquet, both loads, verification
	$(MAKE) reset-databases up build
	$(BENCH) reldoc etl
	$(MAKE) verify

transform: ## Only produce the Parquet files
	$(BENCH) reldoc etl --stage transform

load: ## Only load the existing Parquet (ROUNDS=n to repeat)
	$(BENCH) reldoc etl --stage load --rounds $(or $(ROUNDS),1)

verify: ## Compare the contents of the two DBs
	$(BENCH) reldoc verify

sql: ## Generates sql/schema.sql from the tables in the code
	mkdir -p sql
	$(BENCH) reldoc schema-sql > sql/schema.sql
