"""The shape of the documents the workload reads and writes.

What: `MovieDocument`, `RatingDocument` and `RatingKey`, and the embedded `NamedItem`,
`EmbeddedCast` and `EmbeddedPerson`.
Why: typed documents let the type checker catch a wrong field name in a query or mapper.
"""
