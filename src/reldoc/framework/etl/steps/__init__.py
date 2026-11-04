"""Generic steps that any domain can use.

What: `KeepTablesTransformer` keeps only the final tables; `DriverRows` turns a table into dicts
of plain Python values.
Why: the intermediate tables never reach the Parquet set, and both drivers receive the same
values (`None` for nulls, lists instead of arrays).
"""
