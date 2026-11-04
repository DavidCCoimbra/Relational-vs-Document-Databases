from __future__ import annotations

import argparse

import pytest

from reldoc.console.data.ETLCommand import ETLCommand


@pytest.mark.parametrize("text", ["0", "-3"])
def test_rounds_and_workers_below_one_are_refused(text: str) -> None:
    with pytest.raises(argparse.ArgumentTypeError):
        ETLCommand.at_least_one(text)


def test_a_positive_count_is_accepted() -> None:
    assert ETLCommand.at_least_one("4") == 4
