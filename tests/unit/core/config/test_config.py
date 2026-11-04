from __future__ import annotations

import dataclasses
from pathlib import Path

import pytest
from pydantic import ValidationError

from reldoc.framework.core.config.AppSettings import AppSettings
from reldoc.framework.core.config.DataLevel import DataLevel
from reldoc.framework.core.config.MongoSettings import MongoSettings
from reldoc.framework.core.config.MySQLSettings import MySQLSettings
from reldoc.framework.core.config.RedisSettings import RedisSettings
from reldoc.framework.core.config.Settings import Settings
from reldoc.framework.core.config.SettingsConfig import SettingsConfig
from reldoc.framework.core.config.Target import Target

# --- SettingsConfig ---------------------------------------------------------


def test_config_uses_the_given_prefix_and_the_env_file() -> None:
    cfg = SettingsConfig.create("FOO_")

    assert cfg.get("env_prefix") == "FOO_"
    assert cfg.get("env_file") == ".env"


def test_config_makes_settings_immutable() -> None:
    app = AppSettings()

    with pytest.raises(ValidationError):
        app.workers = 8


@pytest.mark.parametrize("name", ["RELDOC_WORKERS", "RELDOC_POOL_SIZE", "RELDOC_MYSQL_BATCH_SIZE"])
def test_counts_below_one_are_rejected(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    monkeypatch.setenv(name, "0")

    with pytest.raises(ValidationError):
        AppSettings()


def test_empty_variables_fall_back_to_the_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REDIS_PORT", "")

    assert RedisSettings().port == 6379


def test_unknown_variables_are_ignored(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REDIS_SOMETHING_ELSE", "x")

    assert RedisSettings().host == "localhost"


def test_settings_are_read_from_the_env_file(tmp_path: Path) -> None:
    (tmp_path / ".env").write_text("MYSQL_HOST=from-dotenv\n", encoding="utf-8")

    assert MySQLSettings().host == "from-dotenv"


def test_environment_wins_over_the_env_file(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    (tmp_path / ".env").write_text("MYSQL_HOST=from-dotenv\n", encoding="utf-8")
    monkeypatch.setenv("MYSQL_HOST", "from-env")

    assert MySQLSettings().host == "from-env"


# --- MySQLSettings ----------------------------------------------------------


def test_mysql_defaults_point_to_the_local_database() -> None:
    mysql = MySQLSettings()

    assert (mysql.host, mysql.port, mysql.database, mysql.user) == (
        "localhost",
        3306,
        "movies",
        "reldoc",
    )


def test_mysql_url_uses_the_course_driver(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MYSQL_HOST", "mysql")
    monkeypatch.setenv("MYSQL_PASSWORD", "s3cret")

    url = MySQLSettings().url()

    assert url.drivername == "mysql+mysqlconnector"
    assert url.host == "mysql"
    assert url.password == "s3cret"


def test_mysql_url_carries_every_field() -> None:
    url = MySQLSettings(host="db", port=3307, database="test", user="me").url()

    assert (url.host, url.port, url.database, url.username) == ("db", 3307, "test", "me")


def test_mysql_url_hides_the_password_when_rendered() -> None:
    url = MySQLSettings(password="s3cret").url()  # type: ignore[arg-type]

    assert "s3cret" not in str(url)


def test_a_port_that_is_not_a_number_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MYSQL_PORT", "abc")

    with pytest.raises(ValidationError):
        MySQLSettings()


# --- MongoSettings ----------------------------------------------------------


def test_mongo_defaults_use_a_replica_set_with_durable_writes() -> None:
    mongo = MongoSettings()

    assert mongo.port == 27017
    assert mongo.replica_set == "rs0"
    assert mongo.auth_source == "admin"
    assert mongo.durable_writes is True


def test_mongo_durable_writes_can_be_turned_off(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MONGO_DURABLE_WRITES", "false")

    assert MongoSettings().durable_writes is False


def test_passwords_never_show_in_repr(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MONGO_PASSWORD", "s3cret")

    assert "s3cret" not in repr(MongoSettings())


# --- RedisSettings ----------------------------------------------------------


def test_redis_defaults() -> None:
    redis = RedisSettings()

    assert (redis.host, redis.port, redis.db) == ("localhost", 6379, 0)
    assert redis.password.get_secret_value() == ""


def test_redis_reads_its_own_prefix(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REDIS_DB", "3")
    monkeypatch.setenv("MYSQL_HOST", "not-for-redis")

    redis = RedisSettings()

    assert redis.db == 3
    assert redis.host == "localhost"


# --- DataLevel --------------------------------------------------------------


def test_only_the_full_level_has_no_rating_target() -> None:
    assert DataLevel.BASE.rating_target == 100_000
    assert DataLevel.MEDIUM.rating_target == 1_000_000
    assert DataLevel.LARGE.rating_target == 10_000_000
    assert DataLevel.FULL.rating_target is None


@pytest.mark.parametrize(
    ("value", "level"),
    [
        ("100k", DataLevel.BASE),
        ("1m", DataLevel.MEDIUM),
        ("10m", DataLevel.LARGE),
        ("full", DataLevel.FULL),
    ],
)
def test_levels_are_built_from_their_string(value: str, level: DataLevel) -> None:
    assert DataLevel(value) is level
    assert level == value


def test_an_unknown_level_is_rejected() -> None:
    with pytest.raises(ValueError, match="5m"):
        DataLevel("5m")


# --- AppSettings ------------------------------------------------------------


def test_app_defaults() -> None:
    app = AppSettings()

    assert app.level is DataLevel.BASE
    assert app.log_level == "INFO"
    assert app.workers == 1
    assert app.code_version == AppSettings.UNKNOWN_VERSION


def test_data_directories_derive_from_data_dir(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RELDOC_DATA_DIR", "/srv/data")

    app = AppSettings()

    assert app.raw_dir == Path("/srv/data/raw")
    assert app.clean_dir == Path("/srv/data/clean/100k-s42")
    assert app.manifests_dir == Path("/srv/data/manifests")


def test_each_level_has_its_own_clean_directory(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RELDOC_LEVEL", "1m")

    app = AppSettings()

    assert app.level is DataLevel.MEDIUM
    assert app.clean_dir == Path("data/clean/1m-s42")


def test_each_sample_seed_has_its_own_clean_directory(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RELDOC_SAMPLE_SEED", "7")
    monkeypatch.setenv("RELDOC_WORKLOAD_SEED", "")

    app = AppSettings()

    assert app.clean_dir == Path("data/clean/100k-s7")
    assert app.workload_seed == 42


def test_an_unknown_log_level_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RELDOC_LOG_LEVEL", "VERBOSE")

    with pytest.raises(ValidationError):
        AppSettings()


def test_batch_size_depends_on_the_database_and_the_mode() -> None:
    app = AppSettings(
        mysql_batch_size=1,
        mongo_batch_size=2,
        mysql_parallel_batch_size=3,
        mongo_parallel_batch_size=4,
    )

    assert app.batch_size(Target.MYSQL, 1) == 1
    assert app.batch_size(Target.MONGO, 1) == 2
    assert app.batch_size(Target.MYSQL, 4) == 3
    assert app.batch_size(Target.MONGO, 8) == 4


def test_batch_size_rejects_an_unknown_database() -> None:
    with pytest.raises(KeyError):
        AppSettings().batch_size("redis", 1)  # type: ignore[arg-type]  # a value from outside the enum


# --- Settings ---------------------------------------------------------------


def test_load_reads_every_section_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MYSQL_HOST", "mysql")
    monkeypatch.setenv("MONGO_HOST", "mongo")
    monkeypatch.setenv("REDIS_HOST", "redis")
    monkeypatch.setenv("RELDOC_WORKERS", "4")

    settings = Settings.load()

    assert settings.mysql.host == "mysql"
    assert settings.mongo.host == "mongo"
    assert settings.redis.host == "redis"
    assert settings.app.workers == 4


def test_settings_cannot_be_replaced_after_loading() -> None:
    settings = Settings.load()

    with pytest.raises(dataclasses.FrozenInstanceError):
        settings.app = AppSettings()  # type: ignore[misc]


# --- Target -----------------------------------------------------------------


def test_the_two_targets_are_mysql_and_mongo() -> None:
    assert Target.all() == (Target.MYSQL, Target.MONGO)


def test_a_target_reads_and_prints_as_its_name() -> None:
    assert Target("mysql") is Target.MYSQL
    assert f"{Target.MONGO:<6}|" == "mongo |"


def test_every_target_has_a_readable_name() -> None:
    assert Target.MYSQL.label == "MySQL"
    assert Target.MONGO.label == "MongoDB"
