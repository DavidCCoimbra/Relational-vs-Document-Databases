"""The contracts of the workload.

What: `IMovieReader` (R1 to R10) and `IMovieWriter` (W1 to W4) make up `IMovieStore`.
`IStoreProbe` holds what tests and measurements need beyond the workload, and `IProbedStore`
joins both.
Why: the probe stays out of `IMovieStore` on purpose: the cache wraps that contract and must
never see an unsafe write.
"""
