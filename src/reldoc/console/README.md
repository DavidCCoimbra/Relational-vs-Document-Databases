# console

The `reldoc` command line: every `make` target ends up here, inside the `bench` container.

```mermaid
flowchart LR
    IN1(["entry: make target<br/>→ docker compose run bench reldoc …"]):::entry

    Run["run()<br/>console/__init__.py"]
    Kernel["Kernel<br/>parser, logging, dispatch"]
    Base["CommandBase<br/>configure · run"]

    subgraph data
        ETL["ETLCommand"]
        Verify["VerifyCommand"]
        Doctor["DoctorCommand"]
        Sql["SchemaSqlCommand"]
    end

    subgraph tuning
        Optimize["OptimizeCommand"]
        Indexes["IndexesCommand"]
        Plans["PlansCommand"]
    end

    subgraph measure
        Time["TimeCommand"]
        Answers["AnswersCommand"]
        Bench["BenchConcurrency · BenchIndexes ·<br/>BenchImprovements · Storage"]
        Summary["SummaryCommand · FiguresCommand"]
    end

    Extras["extras commands<br/>(registered in the same list)"]

    IN1 --> Run --> Kernel
    Kernel -->|by name| Base
    Base --- data
    Base --- tuning
    Base --- measure
    Base --- Extras

    ETL --> L1["ingestion PipelineFactory"]
    Verify --> L2["ingestion DatabaseVerifier"]
    tuning --> WB["bootstrap Workbench"]
    measure --> WB
    measure --> L3["benchmark measurements"]
    Summary --> L4["benchmark summary · figures"]

    Kernel --> OUT1(["exit: exit code"]):::exit
    measure --> OUT2(["exit: reports in data/manifests"]):::exit
    Summary --> OUT3(["exit: Markdown and charts<br/>in data/results"]):::exit
    data --> OUT4(["exit: loaded and verified databases"]):::exit

    classDef entry fill:#d6f5d6,stroke:#2e7d32
    classDef exit fill:#ffe0b2,stroke:#e65100
```

| Folder | Holds |
|---|---|
| [`Kernel.py`](Kernel.py) | builds the parser from the command list, sets up logging, runs the chosen command |
| [`abstracts/`](abstracts/) | `CommandBase`: a name, a help line, `configure` for the arguments, `run` |
| [`data/`](data/) | build, load and check the data: `etl`, `verify`, `doctor`, `sql` |
| [`tuning/`](tuning/) | indexes, the optimized state and execution plans |
| [`measure/`](measure/) | the measurements and the readable results |

The command list in [`__init__.py`](__init__.py) is the only place that registers the extra
commands next to the core ones.

**How it connects outside:** uses `framework`, `bootstrap`, `ingestion`, `benchmark`, `tuning`,
`workload` and `extras`. Nothing in the core uses it; it is the entry point (`reldoc =
"reldoc.console:run"` in `pyproject.toml`).

More: [docs/4-layers/console-and-bootstrap.md](../../../docs/4-layers/console-and-bootstrap.md)
