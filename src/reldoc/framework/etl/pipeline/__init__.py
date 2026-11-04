"""The pipeline that runs the ETL stages.

What: `Pipeline` runs extract, gates, transform, Parquet and load, and always writes the
manifest, also when a run fails. `PipelineStage` selects the stages to run.
Why: the stages split where data is stored on disk, so `LOAD` can be repeated from the same
Parquet set as many times as a benchmark needs, without extracting again.

Its supporting types live in `enums/`.
"""
