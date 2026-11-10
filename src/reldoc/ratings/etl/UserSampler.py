from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd


class UserSampler:
    @staticmethod
    def whole_users(linked: pd.DataFrame, target: int, seed: int) -> pd.DataFrame:
        counts = linked.groupby("userId").size().sample(frac=1, random_state=seed)
        chosen: list[int] = []
        total = 0

        for user, ratings in counts.items():
            if total + ratings <= target:
                chosen.append(int(str(user)))
                total += int(ratings)

            if total == target:
                break

        return linked[linked["userId"].isin(chosen)]
