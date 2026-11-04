# The ETL pipeline

From the CSVs to two loaded, checked databases. `make rebuild` runs everything: it empties both
databases, runs the ETL and verifies the result.

```mermaid
flowchart LR
    CSV[data/raw CSVs] --> X[extract<br/>4 sources]
    X --> RG{raw gate}
    RG --> T[transform<br/>7 steps]
    T --> CG{clean gate}
    CG --> PQ[(Parquet<br/>data/clean)]
    PQ --> LM[load MySQL] --> FM[finish:<br/>ANALYZE TABLE]
    PQ --> LG[load MongoDB] --> FG[finish:<br/>planCacheClear]
    FM --> V[make verify]
    FG --> V
    X -. inputs, hashes .-> M[(manifest JSON)]
    RG -. report .-> M
    CG -. report .-> M
    LM -. time, counts .-> M
    LG -. time, counts .-> M
```

## Two stages

[`PipelineStage`](../../src/reldoc/framework/etl/pipeline/enums/PipelineStage.py) splits the run at
the Parquet files:

- **`transform`** (`make transform`): extract, the gates and the transformers, then writing the
  Parquet.
- **`load`** (`make load`): reads the Parquet and loads every database. `ROUNDS=n` repeats it.

**Why split here:** the load can be repeated from the same files without extracting again. Even
in a full run, the loaders read back from the Parquet, so they always get the same types.

## The steps

All the pieces are assembled in [`PipelineFactory`](../../src/reldoc/ingestion/pipeline/PipelineFactory.py).

1. **Extract**: TMDB movies and keywords, TMDB credits, MovieLens ratings and links, GeoNames
   cities. Each source reads its files as they are. See [datasets](../1-domain/datasets.md).
2. **Raw gate**: every raw table must have rows.
3. **Transform**, in this order:
   1. `clean_movies`: drops broken and repeated ids;
   2. `sample_ratings`: links to TMDB, samples whole users, computes totals;
   3. `locate_users`: one point per user, near a big city;
   4. `build_movies`: types and joins the movie columns;
   5. `build_credits`: people, cast and crew of the movies in scope;
   6. `embed_credits_subset`: the first 10 cast members and the directors, for MongoDB;
   7. `keep_tables`: keeps only the six clean tables.
4. **Clean gate**: unique keys, required columns, referential integrity between every pair of
   related tables, and the exact number of ratings for the level. If any check fails, the run
   stops before either database is touched.
5. **Parquet**: one file per table in `data/clean/<level>-s<seed>/`. The whole set is replaced
   at once, or not at all.
6. **Load**:
   - each loader creates its schema (MySQL tables, MongoDB collections with `$jsonSchema`
     validators), then writes in batches, parents before children;
   - with several rounds, the order of the two databases rotates, so neither always goes first;
   - the time of each load is recorded, then the row counts are checked against what was planned.
7. **Finish**: after the counts, outside the timed part, so it is not counted in the load time:
   - MySQL runs `ANALYZE TABLE` on every table;
   - MongoDB clears its cached query plans.

   **Why:** without this, the first queries ran with the statistics of empty tables, and the
   "before" timings looked far worse than they were. This happened: R9 measured 992 ms instead
   of 19 ms.

## Verification

`make verify` ([`DatabaseVerifier`](../../src/reldoc/ingestion/verify/DatabaseVerifier.py)) reads
both databases and compares:
- the counts;
- the totals by movie and by user, and the stored totals against the ratings;
- 200 sampled movies field by field, with every rating (value and time) and every credit;
- the user locations and the copy of each location in the ratings;
- the embedded cast and directors.

It fails if any check differs.

## The manifest

Every run writes `data/manifests/<time>_etl_<id>.json`, even when it fails. It records:
- the seed, the data level, the code version, the session and the batch sizes;
- every input file with its SHA-256;
- the gate reports and the transformers that ran;
- each Parquet file;
- each load: its time and its counts.

See [reports](reports.md).
