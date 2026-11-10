.PHONY: bench-batches bench-ingest settle lost-update preflight cpu-quiet cpu-restore

##@ Extras: beyond the assignment

bench-batches: ## Load time of each batch size, one worker, both databases interleaved
	$(BENCH) reldoc bench-batches $(ARGS)

bench-ingest: ## Measure ingestion, with sequential and parallel interleaved and a warmup
	$(BENCH) reldoc bench-ingest $(ARGS)

settle: ## Runs the mixed workload on both databases after a load, not counted
	$(COMPOSE) run --rm --use-aliases bench reldoc settle $(ARGS)

lost-update: ## Demonstrates the lost update, with no transaction, in both databases
	$(BENCH) reldoc lost-update

cpu-quiet: ## Linux, sudo: SMT off, turbo off, performance governor (what preflight expects) until reboot
	bash scripts/extras/quiet_cpu.sh quiet

cpu-restore: ## Linux, sudo: SMT, turbo and the default governor back
	bash scripts/extras/quiet_cpu.sh restore

preflight: ## Checks everything that would spoil an official measurement
	$(BENCH) reldoc preflight $(ARGS)
