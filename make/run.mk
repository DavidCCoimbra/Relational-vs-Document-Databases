.PHONY: level-0 level-1 level-2 level-3 level-4 level-5 level-full summary status

##@ Run, in order: every run is a new session; one that stopped halfway resumes (FRESH=1 starts over)

level-0: ##! The assignment, fastest (~4 min): build, verify, time reads and writes, optimize, again
	FRESH=$(FRESH) RUNS=$(RUNS) bash scripts/run.sh 0

level-1: ##! Class, minutes: build, verify, compare answers, time every query and write, optimize, again
	FRESH=$(FRESH) RUNS=$(RUNS) bash scripts/run.sh 1

level-2: ##! Assignment, ~1 h: plans, storage, concurrency, write cost, before and after
	FRESH=$(FRESH) RUNS=$(RUNS) bash scripts/run.sh 2

level-3: ##! Fair method, Linux: a quiet machine, settling, more blocks, database CPU, lost update
	FRESH=$(FRESH) RUNS=$(RUNS) bash scripts/run.sh 3

level-4: ##! Loading, Linux: sequential against parallel loads, interleaved
	FRESH=$(FRESH) RUNS=$(RUNS) bash scripts/run.sh 4

level-5: ##! Robustness, Linux: another sample seed, and each layer of durability
	FRESH=$(FRESH) RUNS=$(RUNS) bash scripts/run.sh 5

level-full: ##! Every level, 1 to 5, one after the other (MAX=2 stops at 2; 3 to 5 need Linux); resumes
	FRESH=$(FRESH) MAX=$(MAX) RUNS=$(RUNS) bash scripts/run_full.sh

summary: ##! The latest results as tables, also saved as Markdown in data/results
	$(BENCH) reldoc summary $(ARGS)

status: ##! Progress of the running (or latest) level: steps, elapsed, time left; read-only (SESSION=<name>)
	@python3 -I scripts/status.py $(if $(SESSION),--session $(SESSION))
