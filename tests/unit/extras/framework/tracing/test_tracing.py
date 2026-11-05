from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import TYPE_CHECKING, override

from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from reldoc.extras.framework.tracing.LayerTracing import LayerTracing
from reldoc.framework.etl.contracts.ITransformer import ITransformer

if TYPE_CHECKING:
    from reldoc.framework.etl.contracts.TableSet import TableSet
    from reldoc.framework.etl.dtos.RunContextDto import RunContextDto


class DoublingTransformer(ITransformer):
    @property
    @override
    def name(self) -> str:
        return "doubling"

    @override
    def transform(self, tables: TableSet, context: RunContextDto) -> TableSet:
        with ThreadPoolExecutor(1) as pool:
            return pool.submit(dict, tables).result()


def test_a_run_is_one_trace_with_a_span_per_class_tagged_with_its_layer() -> None:
    spans = InMemorySpanExporter()
    tracing = LayerTracing("http://unused", "session-1", exporter=spans)

    code = tracing.run("etl", lambda: len(DoublingTransformer().transform({}, None)))  # type: ignore[arg-type]

    finished = {span.name: span for span in spans.get_finished_spans()}
    assert code == 0
    assert set(finished) == {"reldoc etl", "DoublingTransformer.transform"}
    child, root = finished["DoublingTransformer.transform"], finished["reldoc etl"]
    assert child.parent is not None
    assert child.parent.span_id == root.context.span_id
    assert child.attributes is not None
    assert child.attributes["reldoc.layer"] == "unit"
    assert root.resource.attributes["reldoc.session"] == "session-1"


def test_a_task_on_a_thread_stays_in_the_trace_that_started_it() -> None:
    spans = InMemorySpanExporter()
    tracing = LayerTracing("http://unused", "", exporter=spans)

    def on_a_thread() -> int:
        with ThreadPoolExecutor(1) as pool:
            return pool.submit(DoublingTransformer().transform, {}, None).result().__len__()  # type: ignore[arg-type]

    tracing.run("verify", on_a_thread)

    traces = {span.context.trace_id for span in spans.get_finished_spans()}
    assert len(traces) == 1
