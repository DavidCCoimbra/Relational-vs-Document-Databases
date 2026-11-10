"""The order of the ingestion runs.

What: `IngestionSchedule` builds the ingestion runs (`PlannedIngestionRunDto`), sequential and
parallel in balanced blocks, from a seed.
Why: machine drift must not favour one database or mode over another.

Its supporting types live in `dtos/`.
"""
