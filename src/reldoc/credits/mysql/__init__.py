"""The credits in MySQL.

What: the `people`, `cast_credits` and `crew_credits` tables and the conversion of the Parquet
tables into their rows.
Why: cast and crew have different columns, so they are separate tables, both pointing to
`people` and `movies`.

- `CreditsTables`: the three tables, registered in the shared metadata.
- `CreditsRows`: the rows of each table; renames the columns that are SQL reserved words.
"""
