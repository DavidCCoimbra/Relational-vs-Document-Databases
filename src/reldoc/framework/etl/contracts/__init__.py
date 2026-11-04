"""The contracts of the ETL stages.

What: the interfaces each domain implements, and what flows between the stages.
Why: the `Pipeline` only knows these, never a concrete class, so a domain can be added or
replaced without touching the pipeline.

- `IExtractor`: reads a raw source, without transforming it.
- `ITransformer`: a pure transformation, tables in and tables out.
- `ILoader`: loads the clean set into one target; only `load` is timed.
- `TableSet`: named tables, what circulates between the stages.
- `RunContext`: what identifies a run (seed, level, code version, workers, batch sizes).
"""
