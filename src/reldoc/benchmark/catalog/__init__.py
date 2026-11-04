"""What indexes cost when movies are added and removed.

What: `CatalogWritesMeasurement` adds and removes reserved movies with the same cast in both
databases and returns their latencies.
Why: the client mix never writes movies, credits or genres, so it would not show that cost.
"""
