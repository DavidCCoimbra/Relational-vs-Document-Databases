"""The order of the ingestion runs and of the batch-size sweep.

What: `IngestionSchedule` builds the ingestion runs (`PlannedIngestionRunDto`), sequential and
parallel in balanced blocks; `BatchSchedule` shuffles every batch size and worker count per
round. Both from a seed.
Why: machine drift must not favour one database, mode or batch size over another.

Its supporting types live in `dtos/`.
"""
