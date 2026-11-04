"""Generic ETL framework.

What: extract -> raw gate -> transform -> clean gate -> Parquet -> load into every target.
Why: both databases are loaded from the same Parquet set, after the same checks, with every run
recorded in a manifest. The concrete extractors, transformers and loaders live in the domains.

- `contracts/`: the interfaces the domains implement (`IExtractor`, `ITransformer`, `ILoader`).
- `dtos/`: `RunContextDto`, what identifies a run (seed, level, code version, workers).
- `pipeline/`: `Pipeline` runs the stages; `PipelineStage` says which ones.
- `quality/`: the checks and gates between the stages.
- `parquet/`: the intermediate set on disk.
- `manifest/`: the record of each run, for reproducibility.
- `batches/`: batched, optionally parallel writes, the same for both databases.
- `steps/`: generic transformers and the conversion of tables into driver rows.

Its supporting types live in `contracts/`, `dtos/`.
"""
