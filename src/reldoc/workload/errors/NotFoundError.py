from __future__ import annotations

from reldoc.workload.errors.WorkloadError import WorkloadError


class NotFoundError(WorkloadError):
    @classmethod
    def movie(cls, movie_id: int) -> NotFoundError:
        return cls(f"movie {movie_id}")

    @classmethod
    def user(cls, user_id: int) -> NotFoundError:
        return cls(f"user {user_id}")

    @classmethod
    def rating(cls, user_id: int, movie_id: int) -> NotFoundError:
        return cls(f"rating of user {user_id} for movie {movie_id}")

    @classmethod
    def cast_of(cls, movie_id: int) -> NotFoundError:
        return cls(f"a person in the cast of movie {movie_id}")
