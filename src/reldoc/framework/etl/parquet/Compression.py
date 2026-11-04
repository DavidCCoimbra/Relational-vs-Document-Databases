from __future__ import annotations

from typing import Literal

type Compression = Literal["zstd", "snappy"]
"""A `Literal` and not an enum: pandas types `to_parquet(compression=...)` with these strings."""
