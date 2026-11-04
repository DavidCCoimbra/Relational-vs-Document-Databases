"""The intermediate Parquet set.

What: `ParquetStore` writes and reads one Parquet file per table, replacing the whole set or
nothing, with a stamp of what produced it.
Why: both databases load from the same files with the same types, and a set can be reused when
the code, seed, level and inputs are the same.

- `StoredTableDto`: the evidence of one written file, for the manifest.
- `FileHash`: the SHA-256 of a file, read in chunks.
- `Compression`: the codecs Parquet may use.
"""
