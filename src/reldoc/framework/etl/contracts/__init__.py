"""The contracts of the ETL stages.

What: the interfaces each domain implements, and the tables that flow between the stages.
Why: the `Pipeline` only knows these, never a concrete class, so a domain can be added or
replaced without touching the pipeline.

- `IExtractor`: reads a raw source, without transforming it.
- `ITransformer`: a pure transformation, tables in and tables out.
- `ILoader`: loads the clean set into one target; only `load` is timed, and `finish` then
  leaves the database ready to plan (fresh statistics, no cached plans).
- `TableSet`: named tables, what circulates between the stages.
"""
