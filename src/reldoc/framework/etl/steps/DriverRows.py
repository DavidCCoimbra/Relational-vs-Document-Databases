from __future__ import annotations

from typing import Any

import pandas as pd


class DriverRows:
    """Converts a table into what the drivers accept: dicts of plain Python values."""

    @classmethod
    def of(cls, df: pd.DataFrame) -> list[dict[str, Any]]:
        """The rows of a table as dicts of Python values, with `None` for nulls."""
        columns = [str(column) for column in df.columns]
        values = [[cls._plain(value) for value in df[column].tolist()] for column in columns]
        return [dict(zip(columns, row, strict=True)) for row in zip(*values, strict=True)]

    @classmethod
    def _plain(cls, value: Any) -> Any:  # noqa: ANN401 - values of any column
        """No `pd.NA`, and lists instead of arrays."""
        if isinstance(value, list | tuple | dict) or hasattr(value, "tolist"):
            if isinstance(value, dict):
                return {key: cls._plain(item) for key, item in value.items()}
            items = value.tolist() if hasattr(value, "tolist") else value
            return [cls._plain(item) for item in items]
        return None if pd.isna(value) else value
