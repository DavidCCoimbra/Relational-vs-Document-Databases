from __future__ import annotations

import functools
import inspect
from concurrent.futures import ThreadPoolExecutor
from typing import TYPE_CHECKING, Any, ClassVar

from opentelemetry import context
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, SpanExporter

from reldoc.benchmark.answers.QueryAnswers import QueryAnswers
from reldoc.benchmark.measurement.contracts.IMeasurement import IMeasurement
from reldoc.bootstrap.Workbench import Workbench
from reldoc.framework.core.Project import Project
from reldoc.framework.etl.batches.BatchWriter import BatchWriter
from reldoc.framework.etl.contracts.IExtractor import IExtractor
from reldoc.framework.etl.contracts.ILoader import ILoader
from reldoc.framework.etl.contracts.ITransformer import ITransformer
from reldoc.framework.etl.parquet.ParquetStore import ParquetStore
from reldoc.framework.etl.pipeline.Pipeline import Pipeline
from reldoc.framework.etl.quality.QualityGate import QualityGate
from reldoc.ingestion.verify.contracts.IVerifyReader import IVerifyReader
from reldoc.ingestion.verify.DatabaseVerifier import DatabaseVerifier
from reldoc.tuning.average.contracts.IStoredAverage import IStoredAverage
from reldoc.tuning.indexes.contracts.IIndexManager import IIndexManager
from reldoc.workload.contracts.IMovieReader import IMovieReader
from reldoc.workload.contracts.IMovieWriter import IMovieWriter

if TYPE_CHECKING:
    from collections.abc import Callable


class LayerTracing:
    CONTRACTS: ClassVar[tuple[type, ...]] = (
        IExtractor,
        ITransformer,
        ILoader,
        IMovieReader,
        IMovieWriter,
        IMeasurement,
        IIndexManager,
        IStoredAverage,
        IVerifyReader,
    )
    DRIVERS: ClassVar[dict[type, tuple[str, ...]]] = {
        Pipeline: ("run", "_extract_and_transform", "_load"),
        QualityGate: ("enforce",),
        BatchWriter: ("write_levels",),
        ParquetStore: ("write", "read"),
        DatabaseVerifier: ("verify",),
        QueryAnswers: ("run",),
        Workbench: ("set_optimized",),
    }
    MARK: ClassVar[str] = "__reldoc_traced__"

    def __init__(self, endpoint: str, session: str, exporter: SpanExporter | None = None) -> None:
        resource = Resource.create({"service.name": Project.NAME, "reldoc.session": session or "-"})
        self._provider = TracerProvider(resource=resource)
        self._provider.add_span_processor(
            BatchSpanProcessor(exporter or OTLPSpanExporter(endpoint=endpoint, timeout=2))
        )
        self._tracer = self._provider.get_tracer(Project.NAME)

    def run(self, command: str, call: Callable[[], int]) -> int:
        """`call` as the root span of a trace, every layer's work inside it, sent before return."""
        self._wrap_all()
        try:
            with self._tracer.start_as_current_span(f"reldoc {command}") as span:
                span.set_attribute("reldoc.layer", "console")
                code = call()
                span.set_attribute("reldoc.exit_code", code)
                return code
        finally:
            self._provider.shutdown()

    def _wrap_all(self) -> None:
        self._carry_context_into_threads()
        for contract in self.CONTRACTS:
            names = {n for n in contract.__abstractmethods__ if not n.startswith("_")}  # type: ignore[attr-defined]
            for cls in self._subclasses(contract):
                self._wrap(cls, names)
        for cls, driven in self.DRIVERS.items():
            self._wrap(cls, set(driven))

    def _wrap(self, cls: type, names: set[str]) -> None:
        for name in names:
            method = cls.__dict__.get(name)
            if inspect.isfunction(method) and not getattr(method, self.MARK, False):
                setattr(cls, name, self._traced(cls, name, method))

    def _traced(self, cls: type, name: str, method: Callable[..., Any]) -> Callable[..., Any]:
        tracer = self._tracer
        layer = cls.__module__.split(".")[1]
        if layer == "extras":
            layer = f"extras.{cls.__module__.split('.')[2]}"

        @functools.wraps(method)
        def traced(*args: Any, **kwargs: Any) -> Any:  # noqa: ANN401 - any method
            with tracer.start_as_current_span(f"{cls.__name__}.{name}") as span:
                span.set_attribute("reldoc.layer", layer)
                span.set_attribute("code.namespace", cls.__module__)
                return method(*args, **kwargs)

        setattr(traced, self.MARK, True)
        return traced

    @classmethod
    def _carry_context_into_threads(cls) -> None:
        """The verifier and the loader work on threads; their spans belong to the same trace."""
        submit = ThreadPoolExecutor.submit
        if getattr(submit, cls.MARK, False):
            return

        def submit_in_context(
            pool: ThreadPoolExecutor,
            fn: Callable[..., Any],
            /,
            *args: Any,  # noqa: ANN401 - any task
            **kwargs: Any,  # noqa: ANN401
        ) -> Any:  # noqa: ANN401
            current = context.get_current()

            def in_context(*inner: Any, **named: Any) -> Any:  # noqa: ANN401
                token = context.attach(current)
                try:
                    return fn(*inner, **named)
                finally:
                    context.detach(token)

            return submit(pool, in_context, *args, **kwargs)

        setattr(submit_in_context, cls.MARK, True)
        ThreadPoolExecutor.submit = submit_in_context  # type: ignore[assignment,method-assign]

    @classmethod
    def _subclasses(cls, base: type) -> list[type]:
        found: list[type] = []
        pending: list[type] = list(base.__subclasses__())
        while pending:
            sub = pending.pop()
            found.append(sub)
            pending.extend(sub.__subclasses__())
        return found
