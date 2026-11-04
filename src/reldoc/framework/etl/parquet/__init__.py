"""The intermediate Parquet set.

What: `ParquetStore` writes and reads one Parquet file per table, replacing the whole set or
nothing.
Why: both databases load from the same files with the same types.

- `StoredTableDto`: the evidence of one written file, for the manifest.
- `FileHash`: the SHA-256 of a file, read in chunks.
- `Compression`: the codecs Parquet may use.

Its supporting types live in `dtos/`.
"""
