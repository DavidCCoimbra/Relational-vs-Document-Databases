"""The full ETL pipeline, assembled from the settings.

What: `PipelineFactory` puts together the extractors, transformers and quality gates of the
three domains, the Parquet store and one loader per database that is given.
Why: the order of the transformers matters (ratings decide which movies are in scope before the
catalog and credits are built), and it is written in one place.
"""
