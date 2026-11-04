from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar, override

from reldoc.catalog.mongo.MoviesCollection import MoviesCollection
from reldoc.tuning.average.contracts.IStoredAverage import IStoredAverage
from reldoc.workload.improvements.StoredAverageSchema import StoredAverageSchema
from reldoc.workload.mongo.MongoPipelines import MongoPipelines

if TYPE_CHECKING:
    from pymongo.database import Database

    from reldoc.framework.infrastructure.connections.MongoConnection import MongoDocument


class MongoStoredAverage(IStoredAverage):
    """A plain field: the store's writes keep it right once the improvement is on."""

    FIELD: ClassVar[str] = StoredAverageSchema.FIELD
    INDEX: ClassVar[str] = "imp_movies_genre_average"

    def __init__(self, database: Database[MongoDocument]) -> None:
        self._movies = database[MoviesCollection.NAME]
        self._database = database

    @override
    def apply(self) -> None:
        schema = MoviesCollection.SCHEMA
        properties = {**schema["properties"], self.FIELD: {"bsonType": ["double", "null"]}}
        self._set_validator({**schema, "properties": properties})
        self._movies.update_many({}, [{"$set": {self.FIELD: MongoPipelines.COMPUTED_AVERAGE}}])
        self._movies.create_index(
            [("genres.name", 1), (self.FIELD, -1), ("_id", 1)], name=self.INDEX
        )

    @override
    def remove(self) -> None:
        if any(index["name"] == self.INDEX for index in self._movies.list_indexes()):
            self._movies.drop_index(self.INDEX)
        self._movies.update_many({}, {"$unset": {self.FIELD: ""}})
        self._set_validator(MoviesCollection.SCHEMA)

    def _set_validator(self, schema: dict[str, Any]) -> None:
        self._database.command("collMod", MoviesCollection.NAME, validator={"$jsonSchema": schema})
