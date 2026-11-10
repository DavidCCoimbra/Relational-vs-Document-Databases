.PHONY: time bench-indexes bench-improvements bench-concurrency storage answers plans optimize rebuild-optimized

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

plans: ## Saves the execution plans of R1 to R10, with ARGS="--label baseline"
	$(BENCH) reldoc plans $(ARGS)

optimize: ## Applies the final indexes and improvements, or removes them with ARGS=--off
	$(BENCH) reldoc optimize $(ARGS)

rebuild-optimized: ## Rebuild from scratch, with the final physical design
	$(MAKE) rebuild optimize
