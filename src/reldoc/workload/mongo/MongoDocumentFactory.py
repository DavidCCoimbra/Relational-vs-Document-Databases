from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

from reldoc.credits.CreditRules import CreditRules
from reldoc.credits.enums.CreditType import CreditType
from reldoc.ratings.mongo.GeoJsonPoint import GeoJsonPoint
from reldoc.workload.improvements.StoredAverageSchema import StoredAverageSchema

if TYPE_CHECKING:
    from collections.abc import Mapping

    from reldoc.framework.infrastructure.connections.MongoConnection import MongoDocument
    from reldoc.workload.model.commands.AddMovieCommand import AddMovieCommand
    from reldoc.workload.model.commands.RateMovieCommand import RateMovieCommand
    from reldoc.workload.model.GeoPoint import GeoPoint
    from reldoc.workload.model.Ids import PersonId, UserId


class MongoDocumentFactory:
    @staticmethod
    def rating(command: RateMovieCommand, location: MongoDocument) -> MongoDocument:
        return {
            "_id": {"user_id": command.user_id, "movie_id": command.movie_id},
            "rating": command.score.value,
            "rated_at": command.stored_at,
            "location": location,
        }

    @staticmethod
    def user(user_id: UserId, location: GeoPoint) -> MongoDocument:
        return {
            "_id": user_id,
            "rating_count": 0,
            "rating_sum": 0.0,
            "location": GeoJsonPoint.of(location.longitude, location.latitude),
        }

    @staticmethod
    def movie(
        command: AddMovieCommand, person_names: Mapping[PersonId, str], *, stored_average: bool
    ) -> MongoDocument:
        """The main cast is embedded with the names, so reading a movie takes one document."""
        released = command.release_date
        main_cast = sorted(command.cast, key=lambda c: (c.order, c.person_id, c.character))
        return {
            "_id": command.movie_id,
            "title": command.title,
            "original_language": command.original_language,
            "release_date": datetime(released.year, released.month, released.day, tzinfo=UTC),
            "rating_count": 0,
            "rating_sum": 0.0,
            **({StoredAverageSchema.FIELD: None} if stored_average else {}),
            "genres": [{"id": genre.genre_id, "name": genre.name} for genre in command.genres],
            "companies": [],
            "keywords": [],
            "main_cast": [
                {
                    "person_id": credit.person_id,
                    "name": person_names[credit.person_id],
                    "character": credit.character,
                    "order": credit.order,
                }
                for credit in main_cast[: CreditRules.MAIN_CAST_SIZE]
            ],
            "directors": [],
        }

    @staticmethod
    def cast_credits(command: AddMovieCommand) -> list[MongoDocument]:
        return [
            {
                "_id": credit.credit_id,
                "movie_id": command.movie_id,
                "person_id": credit.person_id,
                "type": CreditType.CAST.value,
                "character": credit.character,
                "order": credit.order,
            }
            for credit in command.cast
        ]
