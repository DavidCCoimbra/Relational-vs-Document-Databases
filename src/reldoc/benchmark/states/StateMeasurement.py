from __future__ import annotations

import logging
from dataclasses import asdict
from typing import TYPE_CHECKING, Any, override

from reldoc.benchmark.concurrency.ClientRunner import ClientRunner
from reldoc.benchmark.concurrency.enums.MovieChoice import MovieChoice
from reldoc.benchmark.concurrency.ProcessClientExecution import ProcessClientExecution
from reldoc.benchmark.concurrency.WorkloadDataLoader import WorkloadDataLoader
from reldoc.benchmark.measurement.contracts.IMeasurement import IMeasurement
from reldoc.benchmark.reporting.DatabaseCpuMeter import DatabaseCpuMeter
from reldoc.benchmark.reporting.EngineStateLog import EngineStateLog
from reldoc.benchmark.reporting.MeasurementReport import MeasurementReport
from reldoc.benchmark.scheduling.StateSchedule import StateSchedule
from reldoc.benchmark.states.CatalogWritesMeasurement import CatalogWritesMeasurement
from reldoc.benchmark.states.dtos.StateOutcomeDto import StateOutcomeDto
from reldoc.benchmark.states.dtos.StateRunDto import StateRunDto
from reldoc.benchmark.states.StateSummarizer import StateSummarizer
from reldoc.framework.core.config.enums.Target import Target

if TYPE_CHECKING:
    from reldoc.benchmark.concurrency.dtos.WorkloadDataDto import WorkloadDataDto
    from reldoc.benchmark.scheduling.dtos.PlannedStateRunDto import PlannedStateRunDto
    from reldoc.benchmark.states.abstracts.StateChangeBase import StateChangeBase, Stores
    from reldoc.benchmark.states.dtos.RunPlanDto import RunPlanDto
    from reldoc.benchmark.states.State import State
    from reldoc.bootstrap.Workbench import Workbench

logger = logging.getLogger(__name__)


class StateMeasurement(IMeasurement[StateOutcomeDto]):
    def __init__(self, workbench: Workbench, change: StateChangeBase, plan: RunPlanDto) -> None:
        self._workbench = workbench
        self._change = change
        self._plan = plan
        self._described: dict[str, dict[str, Any]] = {}
        self._runs: list[StateRunDto] = []
        self._records: list[dict[str, Any]] = []
        self._catalog_rows: list[dict[str, Any]] = []
        self._engines = EngineStateLog(workbench)
        self._current: State | None = None
        self._stores: Stores = {}

    @override
    def run(self) -> StateOutcomeDto:
        workbench, plan, change = self._workbench, self._plan, self._change
        data = WorkloadDataLoader.load(workbench.settings)
        schedule = StateSchedule.build(
            Target.all(),
            change.states(),
            plan.clients,
            blocks=plan.blocks,
            seed=workbench.settings.app.workload_seed,
        )
        self._runs, self._records, self._catalog_rows = [], [], []
        self._engines = EngineStateLog(workbench)
        self._current, self._stores = None, {}
        report = self._new_report()
        pending: list[PlannedStateRunDto] = []
        try:
            with report:
                report.body.update(change.prepare())
                try:
                    for index, run in enumerate(schedule):
                        logger.info("run %d of %d: %s", index + 1, len(schedule), run)
                        self._switch_state(run)
                        self._measure_run(index, run, data)
                        if not run.measured and plan.catalog_writes:
                            pending.append(run)
                        if self.closes_segment(schedule, index):
                            self._flush_catalog_writes(pending, data)
                finally:
                    report.body["summary"] = [
                        asdict(row) for row in StateSummarizer.summarize(self._runs)
                    ]
        finally:
            change.restore()
        return StateOutcomeDto(
            StateSummarizer.summarize(self._runs),
            report.path,
            all(not run.result.total_mismatches for run in self._runs),
        )

    @staticmethod
    def closes_segment(schedule: list[PlannedStateRunDto], index: int) -> bool:
        if index == len(schedule) - 1:
            return True
        run, following = schedule[index], schedule[index + 1]
        return (run.block, run.state) != (following.block, following.state)

    def _new_report(self) -> MeasurementReport:
        plan = self._plan
        report = MeasurementReport(
            self._workbench,
            self._change.LABEL,
            clients=list(plan.clients),
            blocks=plan.blocks,
            duration_s=plan.duration_s,
            warmup_s=plan.warmup_s,
            read_share=plan.read_share,
            catalog_writes=plan.catalog_writes,
        )
        report.body.update(
            catalog_writes=self._catalog_rows,
            states=self._described,
            results=self._records,
            engines=self._engines.records,
        )
        return report

    def _switch_state(self, run: PlannedStateRunDto) -> None:
        if run.state != self._current:
            self._current = run.state
            self._stores = self._change.apply(self._current)
            self._describe(self._current)

    def _measure_run(self, index: int, run: PlannedStateRunDto, data: WorkloadDataDto) -> None:
        plan = self._plan
        result = self._engines.around(
            index,
            plan.pause_s,
            lambda: self._runner(run).run(
                self._stores[run.target],
                data,
                clients=run.clients,
                choice=MovieChoice.UNIFORM,
                duration_s=plan.duration_s if run.measured else plan.warmup_s,
                seed=run.seed,
                block=run.block,
                measured=run.measured,
                target=run.target,
                read_share=plan.read_share,
            ),
        )
        self._runs.append(StateRunDto(run.state, result))
        self._records.append({**result.record(), "state": run.state})

    def _flush_catalog_writes(
        self, pending: list[PlannedStateRunDto], data: WorkloadDataDto
    ) -> None:
        self._catalog_rows.extend(
            self._catalog_writes(self._stores, data, item) for item in pending
        )
        pending.clear()

    def _runner(self, run: PlannedStateRunDto) -> ClientRunner:
        execution = ProcessClientExecution(
            self._workbench.settings, self._change.improvements(run.state)
        )
        meter = DatabaseCpuMeter.for_target(self._workbench, run.target)
        return ClientRunner(execution, database_cpu=meter)

    def _describe(self, state: State) -> None:
        workbench = self._workbench
        for kit in workbench.kits:
            kit.index_manager().refresh_statistics()
        name = ",".join(map(str, state)) or "none"
        if name not in self._described:
            self._described[name] = {
                "index_bytes": {
                    kit.target: kit.index_manager().size_bytes() for kit in workbench.kits
                },
                "plans": workbench.capture_plans(self._change.improvements(state)),
            }

    def _catalog_writes(
        self, stores: Stores, data: WorkloadDataDto, run: PlannedStateRunDto
    ) -> dict[str, Any]:
        seed = self._workbench.settings.app.workload_seed + run.block
        summaries = CatalogWritesMeasurement(
            stores[run.target], data, count=self._plan.catalog_writes, seed=seed
        ).run()
        return {
            "state": list(run.state),
            "block": run.block,
            "target": run.target,
            "by_kind": [asdict(summary) for summary in summaries],
        }
