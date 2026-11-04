from __future__ import annotations

import pytest

from adb.core.errors.ADBError import ADBError
from adb.core.errors.DuplicateRatingError import DuplicateRatingError
from adb.core.errors.DuplicateRecordError import DuplicateRecordError
from adb.core.errors.InvalidValueError import InvalidValueError
from adb.core.errors.NotFoundError import NotFoundError
from adb.core.errors.PipelineError import PipelineError
from adb.core.errors.QualityGateError import QualityGateError
from adb.core.errors.ServiceUnavailableError import ServiceUnavailableError
from adb.core.errors.WorkloadError import WorkloadError

_ALL: list[type[ADBError]] = [
    WorkloadError,
    PipelineError,
    DuplicateRatingError,
    DuplicateRecordError,
    InvalidValueError,
    NotFoundError,
    QualityGateError,
    ServiceUnavailableError,
]


@pytest.mark.parametrize(
    ("error", "parent"),
    [
        (ADBError, Exception),
        (WorkloadError, ADBError),
        (PipelineError, ADBError),
        (DuplicateRatingError, WorkloadError),
        (DuplicateRecordError, WorkloadError),
        (InvalidValueError, WorkloadError),
        (NotFoundError, WorkloadError),
        (QualityGateError, PipelineError),
        (ServiceUnavailableError, ADBError),
    ],
)
def test_hierarchy(error: type[Exception], parent: type[Exception]) -> None:
    assert error.__bases__ == (parent,)


@pytest.mark.parametrize("error", _ALL)
def test_every_error_is_caught_as_an_adb_error(error: type[ADBError]) -> None:
    with pytest.raises(ADBError):
        raise error


def test_workload_and_pipeline_errors_are_separate_families() -> None:
    assert not issubclass(QualityGateError, WorkloadError)
    assert not issubclass(NotFoundError, PipelineError)


def test_every_error_has_its_own_class_name() -> None:
    names = [error.__name__ for error in _ALL]

    assert len(names) == len(set(names))


@pytest.mark.parametrize("error", [ADBError, *_ALL])
def test_every_error_is_documented(error: type[ADBError]) -> None:
    assert error.__doc__
    assert error.__doc__.strip()


def test_errors_keep_their_message() -> None:
    assert str(NotFoundError("movie 42")) == "movie 42"
