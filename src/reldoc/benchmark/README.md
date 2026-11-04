# benchmark

The measurements that compare the two databases, and the reports that keep their evidence.

```mermaid
flowchart LR
    IN1(["entry: Measurement.run()<br/>make time, bench-concurrency, bench-indexes, storage"]):::entry
    IN2(["entry: QueryAnswers.run()<br/>make answers"]):::entry
    IN3(["entry: ResultsSummary / ResultsFigures<br/>make summary, make figures"]):::entry

    subgraph measurements["IMeasurement implementations"]
        timing["timing<br/>QueryTimingMeasurement, TimedSteps"]
        concurrency["concurrency<br/>ConcurrencyMeasurement, ClientRunner,<br/>ProcessClientExecution, SimulatedClient"]
        states["states<br/>StateMeasurement, CatalogWritesMeasurement"]
        storage["storage<br/>StorageMeasurement"]
    end

    answers["answers<br/>QueryAnswers, PlainValue, AnswersMarkdown"]

    measurement["measurement<br/>IMeasurement, LatencyStats"]
    scheduling["scheduling<br/>BalancedOrder, schedules"]
    metrics["metrics<br/>IRunObserver, NullRunObserver"]
    reporting["reporting<br/>MeasurementReport, ManifestFile,<br/>EngineStateReader, DatabaseCpuMeter"]

    subgraph readable
        summary["summary<br/>ReportShelf, ResultsSummary, MarkdownTable"]
        figures["figures<br/>ResultsFigures"]
    end

    IN1 --> measurements
    IN2 --> answers
    measurements --> measurement & scheduling & reporting
    concurrency --> metrics
    measurements & answers --> S["workload stores<br/>tuning plans"]
    answers --> reporting
    reporting --> OUT1(["exit: JSON reports<br/>data/manifests"]):::exit
    measurements --> OUT0(["exit: outcome DTOs<br/>with the report path"]):::exit
    answers --> OUT2(["exit: answers .md<br/>data/results"]):::exit

    OUT1 --> IN3
    IN3 --> summary & figures
    summary --> OUT3(["exit: session .md<br/>data/results"]):::exit
    figures --> OUT4(["exit: figures PDF and PNG<br/>data/results"]):::exit

    classDef entry fill:#d6f5d6,stroke:#2e7d32
    classDef exit fill:#ffe0b2,stroke:#e65100
```

| Folder | Holds |
|---|---|
| [timing/](timing/) | the time of each read and write, one call at a time |
| [answers/](answers/) | the result of each read in both databases, compared |
| [concurrency/](concurrency/) | simulated clients, one process each, against both databases |
| [states/](states/) | the same cycle before and after each index group or improvement |
| [storage/](storage/) | the space data and indexes take |
| [measurement/](measurement/) | the contract every measurement implements, and latency statistics |
| [scheduling/](scheduling/) | the balanced, seeded order of the runs |
| [metrics/](metrics/) | what a run reports as it goes (the core does nothing with it) |
| [reporting/](reporting/) | the JSON report: header, machine, engine state, database CPU |
| [summary/](summary/) | one session's reports as Markdown tables |
| [figures/](figures/) | the same reports as charts |

**How it connects outside:** it uses `bootstrap` (the `Workbench`), `workload`, `tuning.plans`
and `framework.core`. `console` and `extras` use it, and the extras plug their own
`IClientExecution`, `IRunObserver` and measurements into it.

More: [docs/4-layers/benchmark.md](../../../docs/4-layers/benchmark.md).
