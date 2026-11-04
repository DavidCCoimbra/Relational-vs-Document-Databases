# Import rules

Four contracts in [`pyproject.toml`](../../pyproject.toml) (`[tool.importlinter]`) are checked
by `lint-imports` on every `make check`. A wrong import fails the build, so the
[overview diagram](overview.md) cannot drift from the code.

## 1. Layers

From top to bottom; a layer may import any layer below it, never one above:

1. `console`
2. `benchmark`
3. `bootstrap`
4. `ingestion` | `tuning`
5. `workload`
6. `catalog` | `credits` | `ratings`
7. `framework.etl`
8. `framework.infrastructure`
9. `framework.core`

Packages on the same line (joined by `|`) are siblings: they may not import each other.

**Why:** each layer can be understood and tested with only what is below it. The generic parts
(`framework`) never learn about movies; the domains never learn about measuring; and the
measurements never create their own stores, they get them from `bootstrap`.

## 2. The domains do not know each other

`catalog`, `credits` and `ratings` are independent: none imports another.

**Why:** each source (TMDB metadata, TMDB credits, MovieLens + GeoNames) is handled in one
place, with its own ETL steps and its own tables and collections. Joining them is the job of the
layers above (`ingestion` orders the loads; `workload` queries across them), so a change to one
source stays inside its domain.

## 3. The two adapters do not know each other

`workload.mysql` and `workload.mongo` are independent.

**Why:** each database gets its own idiomatic implementation of the same contract. If the Mongo
store borrowed from the MySQL one, the comparison would no longer be between two designs. What
both genuinely share (queries, commands, results, errors, improvements) lives in the neutral
`workload` packages above them.

## 4. The core does not know the extras

`benchmark`, `bootstrap`, `ingestion`, `tuning`, `workload`, the three domains and `framework`
may not import `reldoc.extras`.

**Why:** the core is what the assignment asks for, and it must read and run on its own. The
extras use the core, never the other way round. Only `console` (not in the list) may import
extras, to register their commands. Details in [core vs extras](core-vs-extras.md).

## When a contract fails

`lint-imports` names the contract and the import chain that breaks it. The fix is almost never
to loosen the contract: move the shared piece down to a layer both sides may use, or pass the
dependency in from `bootstrap`.
