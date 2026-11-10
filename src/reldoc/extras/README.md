# extras

Everything beyond the assignment, in the same paths as the core, so each extra sits next to
what it extends.

```mermaid
flowchart LR
    IN1(["entry: console/__init__ registers the extra commands<br/>make bench-batches, bench-ingest, settle, lost-update, preflight"]):::entry
    IN3(["entry: scripts/extras, levels 3–5"]):::entry

    subgraph x_console["extras/console"]
        commands["measure: BenchIngest,<br/>LostUpdate, Preflight, Settle"]
    end

    subgraph x_benchmark["extras/benchmark"]
        xmeasures["IngestionMeasurement, SettleMeasurement,<br/>LostUpdateMeasurement"]
        xhelpers["measurement/TimedLoad, scheduling, preflight"]
    end

    subgraph core["core contracts it implements"]
        CB["console CommandBase"]
        IM["benchmark IMeasurement"]
    end

    IN1 --> commands
    IN3 --> commands
    commands --> xmeasures
    xmeasures --> xhelpers
    commands -.is a.-> CB
    xmeasures -.is a.-> IM

    xmeasures --> OUT1(["exit: JSON reports<br/>data/manifests"]):::exit

    classDef entry fill:#d6f5d6,stroke:#2e7d32
    classDef exit fill:#ffe0b2,stroke:#e65100
```

| Folder | Mirrors | Holds |
|---|---|---|
| [benchmark/](benchmark/) | `reldoc/benchmark` | load timing, sequential against parallel loads, settle, lost update, preflight |
| [console/](console/) | `reldoc/console` | the extra commands |

**How it connects outside:** it uses the core (`framework`, `bootstrap`, `benchmark`, `tuning`,
`workload`, the domain ETL) through its contracts. Only `console` imports it: `console/__init__`
registers the extra commands. No other core package knows the extras exist.

More: [docs/2-architecture/core-vs-extras.md](../../../docs/2-architecture/core-vs-extras.md).
