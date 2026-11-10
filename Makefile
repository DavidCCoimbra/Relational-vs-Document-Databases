.DEFAULT_GOAL := help
.PHONY: help help-all

# The native engine, even if Docker Desktop made itself the default: its VM would skew results.
export DOCKER_CONTEXT ?= default
COMPOSE := docker compose
PROJECT := reldoc-movies
# What identifies the code behind every result, without git: a hash of every file that matters.
export RELDOC_CODE_VERSION := $(shell scripts/code_version.sh)
export BENCH_UID := $(shell id -u)
export BENCH_GID := $(shell id -g)
BENCH := $(COMPOSE) run --rm bench

# The targets live in make/, one file per area; `make help` lists them in this order.
include make/run.mk make/setup.mk make/data.mk make/measure.mk make/quality.mk make/report.mk make/extras.mk

help: ##! The essential commands; `make help-all` lists every one
	@awk 'BEGIN {FS = ":.*##! "} /^##@ / {section = substr($$0, 5); shown = 0} \
		/^[a-zA-Z0-9_-]+:.*##! / {if (!shown) {printf "\n%s\n", section; shown = 1} \
		printf "  %-20s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

help-all: ##! Every command, by section
	@awk 'BEGIN {FS = ":.*##!? "} /^##@ / {printf "\n%s\n", substr($$0, 5)} \
		/^[a-zA-Z0-9_-]+:.*##!? / {printf "  %-20s %s\n", $$1, $$2}' $(MAKEFILE_LIST)
