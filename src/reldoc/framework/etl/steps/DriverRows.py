from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


class DriverRows:
    @classmethod
    def of(cls, df: pd.DataFrame) -> list[dict[str, Any]]:
        columns = [str(column) for column in df.columns]
        values = [[cls._plain(value) for value in df[column].tolist()] for column in columns]
        return [dict(zip(columns, row, strict=True)) for row in zip(*values, strict=True)]

    @classmethod
    def _plain(cls, value: Any) -> Any:  # noqa: ANN401 - values of any column
        """No `pd.NA`, and lists instead of arrays."""
        match value:
            case dict():
                return {key: cls._plain(item) for key, item in value.items()}
            case np.ndarray():
                return [cls._plain(item) for item in value.tolist()]
            case list() | tuple():
                return [cls._plain(item) for item in value]
            case np.number() | np.bool_() | np.str_():
                value = value.item()
        return None if pd.isna(value) else value
