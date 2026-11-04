"""The catalog in MongoDB.

What: `MoviesCollection` holds the `$jsonSchema` validator of the `movies` collection and turns
the Parquet `movies` table into its documents.
Why: the document side embeds the lists (genres, companies, keywords) in each movie, the
alternative the study compares against the normalised MySQL schema.
"""
