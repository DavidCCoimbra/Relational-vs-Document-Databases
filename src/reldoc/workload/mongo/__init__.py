"""The workload in MongoDB.

What: `MongoMovieStore` composes `MongoMovieReader`, `MongoMovieWriter` and `MongoStoreProbe`.
`MongoPipelines` holds every filter and pipeline of the operations (the probe keeps its own),
`MongoDocumentMapper` turns documents into results, and `MongoDocumentFactory` builds the
documents the writes insert.
Why: the movie embeds its genres, main cast and directors, so the movie page is one document;
ratings stay in their own collection, keyed by the user and movie pair.
"""
