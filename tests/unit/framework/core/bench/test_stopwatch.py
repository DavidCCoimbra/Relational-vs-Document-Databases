from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from reldoc.framework.core.bench.Stopwatch import Stopwatch

if TYPE_CHECKING:
    from collections.abc import Callable

_CLOCK = "reldoc.framework.core.bench.Stopwatch.perf_counter_ns"


def fake_clock(*readings: int) -> Callable[[], int]:
    values = iter(readings)
    return lambda: next(values)


def test_starts_with_nothing_measured() -> None:
    sw = Stopwatch()

    assert sw.elapsed_ns == 0
    assert sw.elapsed_ms == 0.0


def test_measures_the_time_inside_the_block(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_CLOCK, fake_clock(1_000, 3_501_000))

    with Stopwatch() as sw:
        pass

    assert sw.elapsed_ns == 3_500_000
    assert sw.elapsed_ms == 3.5


def test_records_the_time_even_when_the_block_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_CLOCK, fake_clock(0, 2_000_000))
    sw = Stopwatch()

    with pytest.raises(RuntimeError), sw:
        raise RuntimeError

    assert sw.elapsed_ms == 2.0


def test_does_not_swallow_exceptions() -> None:
    with pytest.raises(ValueError, match="boom"), Stopwatch():
        raise ValueError("boom")


def test_enter_returns_the_stopwatch_itself() -> None:
    sw = Stopwatch()

    with sw as entered:
        assert entered is sw


def test_can_be_reused_and_keeps_only_the_last_measurement(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(_CLOCK, fake_clock(0, 5, 100, 107))
    sw = Stopwatch()

    with sw:
        pass
    with sw:
        pass

    assert sw.elapsed_ns == 7


def test_the_real_clock_never_goes_backwards() -> None:
    with Stopwatch() as sw:
        sum(range(1_000))

    assert sw.elapsed_ns >= 0


def test_rejects_undeclared_attributes() -> None:
    sw = Stopwatch()

    with pytest.raises(AttributeError):
        sw.typo = 1  # type: ignore[attr-defined]
