from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd


class UserSampler:
    @staticmethod
    def whole_users(ratings: pd.DataFrame, target: int, seed: int) -> pd.DataFrame:
        counts = ratings.groupby("userId").size().sample(frac=1, random_state=seed)
        chosen: list[int] = []
        total = 0

        for user, rating_count in counts.items():
            if total + rating_count <= target:
                chosen.append(int(str(user)))
                total += int(rating_count)

            if total == target:
                break

        return ratings[ratings["userId"].isin(chosen)]
