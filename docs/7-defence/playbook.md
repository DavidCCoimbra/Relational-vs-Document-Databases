# Defence playbook

In the practical defence, the professor reads the code, injects bugs and hands it back. This page
is the order to search in: the fastest checks first, then the page and file for each kind of
symptom.

## 1. See what changed

If the code comes back in the repository, `git status` and `git diff` list every changed line.
This is the fastest clue; start here when it is available.

## 2. Run the checks, from fastest to slowest

| Step | Command | Time | Catches |
|---|---|---|---|
| 1 | `make check` | seconds | syntax, types (mypy strict), broken import rules, unit tests of queries, pipelines, writers, loaders, verify |
| 2 | `make up` then `make doctor` | seconds | a database that does not start or answer, wrong settings |
| 3 | `make rebuild` | ~1 min | the ETL: gates on the raw and clean data, load counts, then the `verify` checks |
| 4 | `make answers` | seconds | a query that answers differently in the two databases, named R1–R10 |
| 5 | `make test-integration` | seconds | R5 and R9 compared on several inputs, connections, transactions |
| 6 | `make level-1` | ~3 min | the whole path, including writes and the optimized state |

A failing unit test names the file and the expected value: start from there. When everything
passes but a number looks wrong, use `make plans` to compare the execution plans.

## 3. From symptom to code

| Symptom | Read first | Then |
|---|---|---|
| `make answers` shows `DIFF` for a query | the query's section in [queries](../5-databases/queries.md) | `src/reldoc/workload/mysql/MySQLQueries.py` or `src/reldoc/workload/mongo/MongoPipelines.py`; the answers `.md` shows both results side by side |
| R9 differs, or locations do not match | [spatial](../5-databases/spatial.md) | axis order (long-lat), SRID 4326, the radius in radians (km / 6370.986), the copied location in ratings |
| `verify`: counts or fields differ | [ingestion](../4-layers/ingestion.md), [pipeline](../3-data-flow/pipeline.md) | the domain's transformers and load plans ([catalog, credits, ratings](../4-layers/catalog-credits-ratings.md)) |
| `verify`: stored totals differ from the ratings | [consistency](../5-databases/consistency.md) | the writers' totals update (`_adjust_totals`), with the same counts and deltas in both |
| `verify`: embedded cast does not match | [data model](../5-databases/data-model.md) | `EmbedCreditsSubsetTransformer`: sort order and `CreditRules.MAIN_CAST_SIZE` |
| ETL stops: `wrong counts in '<target>'` | [ingestion](../4-layers/ingestion.md) | the loader of that target and its load plan |
| ETL stops at a gate | [pipeline](../3-data-flow/pipeline.md) | the gate named in the manifest (`data/manifests/*_etl_*.json`) |
| A write raises the wrong error, or none | [workload](../4-layers/workload.md) | error mapping: 1062 and 1452 in MySQL, 11000 and 121 in MongoDB |
| An index does not help after `optimize` | [indexes](../5-databases/indexes.md) | `IndexCatalog`: columns and order of the group; `make optimize` prints what is in place |
| `make check` fails on imports | [import rules](../2-architecture/import-rules.md) | the contract named in the error |
| A command is missing or crashes at start | [console and bootstrap](../4-layers/console-and-bootstrap.md) | the command list in `src/reldoc/console/__init__.py`, settings in `.env` |

## 4. Before handing it back

1. `make format && make check`: green.
2. `make rebuild`: the verify passes all checks.
3. `make answers`: 10 of 10 the same.
4. Say what broke, where, and which check caught it. Being able to say that is what is graded.

## Worth knowing by heart

- The 9 reads and 4 writes, and how each database answers them:
  [queries](../5-databases/queries.md).
- Why Mongo embeds the cast but references the ratings: [data model](../5-databases/data-model.md).
- The equivalence evidence: `verify` checks the data, `answers` checks the queries.
- Where the time is measured, and what is left out of it (setup, `finish`):
  [benchmark](../4-layers/benchmark.md).
