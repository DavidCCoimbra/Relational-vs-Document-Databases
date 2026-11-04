from __future__ import annotations

import pytest

from reldoc.benchmark.measurement.dtos.SampleDto import SampleDto
from reldoc.benchmark.measurement.LatencyStats import LatencyStats

# --- LatencyStats --------------------------------------------------------------


def test_the_percentile_is_the_nearest_rank() -> None:
    values = [float(v) for v in range(1, 101)]
    assert LatencyStats.percentile(values, 0.95) == 95.0
    assert LatencyStats.percentile([3.0], 0.99) == 3.0


@pytest.mark.parametrize(("size", "p95"), [(20, 19.0), (30, 29.0)])
def test_the_p95_rounds_the_rank_up(size: int, p95: float) -> None:
    values = [float(i) for i in range(1, size + 1)]

    assert LatencyStats.percentile(values, 0.95) == p95


def test_latencies_are_summarised_per_kind_in_milliseconds() -> None:
    samples = [SampleDto("R1", 1_000_000), SampleDto("R1", 3_000_000), SampleDto("W1", 2_000_000)]
    summary = LatencyStats.by_kind(samples)
    assert [(item.kind, item.count, item.p50_ms) for item in summary] == [
        ("R1", 2, 2.0),
        ("W1", 1, 2.0),
    ]
