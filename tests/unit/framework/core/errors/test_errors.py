from __future__ import annotations

import pytest

from reldoc.framework.core.errors.PipelineError import PipelineError
from reldoc.framework.core.errors.QualityGateError import QualityGateError
from reldoc.framework.core.errors.ReldocError import ReldocError
from reldoc.framework.core.errors.ServiceUnavailableError import ServiceUnavailableError

_ALL: list[type[ReldocError]] = [PipelineError, QualityGateError, ServiceUnavailableError]


@pytest.mark.parametrize(
    ("error", "parent"),
    [
        (ReldocError, Exception),
        (PipelineError, ReldocError),
        (QualityGateError, PipelineError),
        (ServiceUnavailableError, ReldocError),
    ],
)
def test_hierarchy(error: type[Exception], parent: type[Exception]) -> None:
    assert error.__bases__ == (parent,)


@pytest.mark.parametrize("error", _ALL)
def test_every_error_is_caught_as_an_reldoc_error(error: type[ReldocError]) -> None:
    with pytest.raises(ReldocError):
        raise error


def test_errors_keep_their_message() -> None:
    assert str(PipelineError("load failed")) == "load failed"
