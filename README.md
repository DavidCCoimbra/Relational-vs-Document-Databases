# reldoc: MySQL vs MongoDB on the same movie data

A comparative study of MySQL and MongoDB with the same data: TMDB movies and credits, MovieLens
ratings (sampled to 100,000) and GeoNames cities (to place each user). Both databases are built,
loaded, verified as equivalent, queried (R1 to R9) and written to (W1 to W4), then measured
before and after the indexes and improvements chosen for each.

This page shows how to run it. [`docs/`](docs/README.md) explains the domain, the architecture,
the data flow, each layer, the comparison of the two databases, the results and the defence.

## Setup

Needs Docker, [uv](https://docs.astral.sh/uv/) and Kaggle credentials in `~/.kaggle`.

```sh
make env      # .env with generated secrets
make install  # Python dependencies
make data     # the datasets from Kaggle, checked against data/raw.sha256
make build    # the client image
make up       # MySQL and MongoDB
```

### Getting the data

`make data` downloads two Kaggle datasets into `data/raw/` and checks them against
`data/raw.sha256`. It needs, once per machine:

1. **uv** on the `PATH`. Install it with `curl -LsSf https://astral.sh/uv/install.sh | sh`,
   then open a new terminal; `uvx --version` must answer.
2. **A Kaggle API token.** On kaggle.com, sign in, then *Settings* → *API* → *Create New Token*.
   Keep it in one of these places:
   - a token string: save it in `~/.kaggle/access_token`, or export `KAGGLE_API_TOKEN=<token>`;
   - a downloaded `kaggle.json`: move it to `~/.kaggle/kaggle.json`.

   Then `chmod 600 ~/.kaggle/*`: the file is a secret, and the CLI refuses one others can read.
3. **The rules of both datasets accepted** on their Kaggle pages ([movies](https://www.kaggle.com/datasets/rounakbanik/the-movies-dataset),
   [cities](https://www.kaggle.com/datasets/marcobics/world-cities-database)) if Kaggle asks,
   or the download answers 403.

If `make data-check` reports a mismatch, the datasets changed upstream since the project was
made; the results would not be comparable.

On Linux, Docker must run without `sudo`: `sudo usermod -aG docker $USER`, then log out and in
(`docker ps` must answer). The Makefile uses the native engine (`DOCKER_CONTEXT=default`), never
Docker Desktop.

## How to run

Six levels, from what the class needs to the research campaign. Each runs on its own, and every
run is a new session kept as history. A run that stopped halfway is continued by the next one,
from the step where it stopped; `FRESH=1` starts over instead. Every report lands in
`data/manifests/`, and each level keeps its progress and the log of every step in its session
folder there.

| Level | Command | Question it answers | Time | Machine |
|---|---|---|---|---|
| 1. Class | `make level-1` | Does it work, and what does each query and write cost, before and after optimizing? | minutes | any |
| 2. Assignment | `make level-2` | Everything the assignment asks: plans, storage, concurrency and the cost of indexes on writes, before and after | about 1 h | any |
| 3. Fair method | `make level-3` | Are the numbers trustworthy? Level 2 with a quiet machine, settled loads, more blocks, the database's CPU | about 3 h | Linux |
| 4. Each engine at its best | `make level-4` | Did each database get a fair configuration? Batch sizes, parallel and bulk loads, index builds | about 2 h | Linux |
| 5. Robustness | `make level-5` | Do the conclusions hold with another sample, a cold cache, less durability, other cores, another network? | about 4 h | Linux |
| 6. Scale | `make level-6` | Do they hold at 1M, 10M and the full dataset? | many hours | Linux |

`RUN_DRY=1 scripts/run.sh N` lists a level's steps without running them.

## Reading the results

Every name starts with the UTC time (`2026_11_04_201914_…`), like Laravel's migrations, so a
plain listing of `data/manifests/`, `data/results/` or `data/code/` reads in the order things
happened. A level's session, its results and the archive of its code share the time and the
code version: `2026_11_04_201914_level-1_5bf7b6f18440`.

Every level ends with its results in `data/results/`:
- `<session>.md` holds the tables, side by side: the load times, the equivalence checks, the time of
  each query and write before and after optimizing (with how much faster), storage,
  concurrency, and the index and improvement states. It is also printed when the level ends.
- `<session>-figures/` holds the same as charts, in PDF (for the report) and PNG.
- `<session>-answers.md` and `<session>-answers-optimized.md` hold what each query (R1 to R9)
  returned in each database, side by side when they differ, before and after optimizing. A
  level stops if any answer differs: a time only counts if both answered the same.

`make ui` opens every session in a browser app (http://localhost:8501) to read, compare and
explore them. `make summary` and `make figures` redo both from the latest reports at any time. `make clean`
deletes every run's records (manifests, results, code archives, logs) and keeps the data.

To watch a level as it runs, `make level-1 MONITORING=1` (or `level-2`) starts Prometheus,
Grafana and a Pushgateway, and prints the links. The "Benchmark live" dashboard
(http://localhost:3000/d/reldoc-benchmark) shows the step the level is on, each read with MySQL
and MongoDB side by side, inserts, updates and deletes in their own panels, and the databases
under concurrent clients. The exporters cost the databases some CPU, so those results are marked
"not an official result", and the levels 3 to 6 refuse it.

What level 1 leaves behind:
- the ETL manifest, with the load time of each database;
- the verification report (`verify-*.json`);
- two timing reports (`time-*.json`), before and after optimizing, with the median and p95 of
  each query and write.

Level 2 adds:
- the plans (`plans-*`) and the storage (`storage-*`), before and after;
- the concurrency runs (`concurrency-*`);
- the index and improvement states (`indexes-*`, `improvements-*`), with reads and writes-only.

## One thing at a time

`make help` shows the essentials (the levels, setup and checks); `make help-all` lists every
command by section, for running one piece alone while you work on it. The most used:
- `make rebuild` recreates both databases from scratch and verifies them;
- `make time` times every query and write (`ARGS="--optimized --detailed"`);
- `make answers` runs each query once in both databases and compares what they return;
- `make optimize` applies the final indexes and improvements (`ARGS=--off` removes them);
- `make plans`, `make storage`, `make bench-concurrency`, `make bench-indexes`;
- `make check` runs the format, lint, type, architecture and unit-test checks.

The measurements beyond the assignment are under "Extras" in `make help-all`; their code is in
`src/reldoc/extras/`, and the core never imports it.

## Sources

- TMDB and MovieLens: [The Movies Dataset](https://www.kaggle.com/datasets/rounakbanik/the-movies-dataset) on Kaggle.
- Cities: the GeoNames `cities15000` extract, [World Cities Database](https://www.kaggle.com/datasets/marcobics/world-cities-database) on Kaggle, CC BY 4.0, data by [GeoNames](https://www.geonames.org/).
