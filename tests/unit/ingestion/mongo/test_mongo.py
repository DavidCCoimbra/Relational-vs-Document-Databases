from __future__ import annotations

import json
from typing import TYPE_CHECKING
from unittest.mock import MagicMock

from reldoc.framework.core.config.enums.Target import Target
from reldoc.ingestion.mongo.MongoLoader import MongoLoader
from reldoc.ingestion.mongo.MongoLoadPlan import MongoLoadPlan
from reldoc.ingestion.mongo.MongoSchema import MongoSchema

if TYPE_CHECKING:
    import pandas as pd

COLLECTIONS = {"movies", "users", "ratings", "credits", "people"}
COLLECTIONS_IN_ORDER = list(MongoLoadPlan.SCHEMAS)


def test_the_plan_knows_the_five_collections_and_their_validators() -> None:
    assert set(MongoLoadPlan.SCHEMAS) == COLLECTIONS
    assert all(schema["bsonType"] == "object" for schema in MongoLoadPlan.SCHEMAS.values())


def test_the_script_creates_every_collection_with_its_validator() -> None:
    script = MongoSchema.create_js()

    assert script.startswith("// Generated from the collections in the code")
    for name, schema in MongoLoadPlan.SCHEMAS.items():
        start = script.index(f'db.createCollection("{name}", ') + len(
            f'db.createCollection("{name}", '
        )
        options = json.loads(script[start : script.index(");", start)])
        assert options == MongoSchema.options(schema)
        assert options["validationLevel"] == "strict"


def test_the_levels_follow_the_same_order_as_mysql(clean_tables: dict[str, pd.DataFrame]) -> None:
    levels = MongoLoadPlan.levels(clean_tables)

    assert [{p.name for p in level} for level in levels] == [
        {"people", "users"},
        {"movies"},
        {"credits", "ratings"},
    ]


def test_prepare_recreates_every_collection_with_a_strict_validator(
    clean_tables: dict[str, pd.DataFrame],
) -> None:
    database = MagicMock()
    mongo_loader = MongoLoader(database, batch_size=10, workers=1)

    mongo_loader.prepare(clean_tables)

    assert {c.args[0] for c in database.drop_collection.call_args_list} == COLLECTIONS
    created = {c.args[0]: c.kwargs for c in database.create_collection.call_args_list}
    assert set(created) == COLLECTIONS
    assert created["ratings"]["validator"] == {"$jsonSchema": MongoLoadPlan.SCHEMAS["ratings"]}
    assert created["ratings"]["validationAction"] == "error"


def test_load_inserts_every_document_in_batches(clean_tables: dict[str, pd.DataFrame]) -> None:
    database = MagicMock()
    mongo_loader = MongoLoader(database, batch_size=1, workers=1)
    mongo_loader.prepare(clean_tables)

    written = mongo_loader.load()

    assert written == {"people": 2, "users": 2, "movies": 1, "credits": 2, "ratings": 2}
    assert database.__getitem__.return_value.insert_many.call_count == 9


def test_the_target_is_mongo() -> None:
    assert MongoLoader(MagicMock(), batch_size=1, workers=1).target is Target.MONGO


def test_finishing_clears_the_plan_cache_of_every_collection() -> None:
    database = MagicMock()

    MongoLoader(database, batch_size=1, workers=1).finish()

    cleared = [c.args for c in database.command.call_args_list]
    assert cleared == [("planCacheClear", name) for name in COLLECTIONS_IN_ORDER]
