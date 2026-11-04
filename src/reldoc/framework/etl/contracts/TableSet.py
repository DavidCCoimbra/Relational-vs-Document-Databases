from __future__ import annotations

from collections.abc import Mapping

import pandas as pd

type TableSet = Mapping[str, pd.DataFrame]
