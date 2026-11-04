# framework

The generic machinery every other package builds on: settings, files, the ETL engine and the
database connections. It knows nothing about movies.

```mermaid
flowchart LR
    IN1(["entry: PipelineFactory builds a Pipeline<br/>(ingestion)"]):::entry
    IN2(["entry: Settings.load()<br/>(every command)"]):::entry
    IN3(["entry: HealthCheckRunner.run()<br/>(make doctor)"]):::entry

    subgraph core
        Settings["Settings<br/>MySQL · Mongo · App"]
        Files["JsonFile · RecordName"]
        Stopwatch
        Errors["ReldocError and subclasses"]
    end

    subgraph etl
        Pipeline
        Contracts["IExtractor · ITransformer · ILoader"]
        Gate["QualityGate<br/>+ checks"]
        Parquet["ParquetStore"]
        Batch["BatchWriter"]
        Manifest["RunManifestDto"]
    end

    subgraph infrastructure
        Conn["MySQLConnection · MongoConnection"]
        Health["HealthCheckRunner"]
        Servers["MySQL/MongoServerState"]
    end

    IN1 --> Pipeline
    IN2 --> Settings
    IN3 --> Health
    Pipeline -->|extract, transform| Contracts
    Pipeline -->|raw and clean| Gate
    Pipeline -->|write then read back| Parquet
    Pipeline -->|"prepare · load (timed) · count · finish"| Contracts
    Pipeline --> Stopwatch
    Pipeline --> Manifest
    Manifest --> Files
    Health --> Conn
    Conn --> Settings
    Batch -. used by loaders .-> Contracts

    Manifest --> OUT1(["exit: manifest JSON<br/>data/manifests"]):::exit
    Parquet --> OUT2(["exit: clean Parquet<br/>data/clean"]):::exit
    Health --> OUT3(["exit: HealthCheckStatusDto"]):::exit
    Conn --> OUT4(["exit: engines and clients<br/>for the other layers"]):::exit

    classDef entry fill:#d6f5d6,stroke:#2e7d32
    classDef exit fill:#ffe0b2,stroke:#e65100
```

| Folder | Holds |
|---|---|
| [`core/`](core/) | settings and enums (`Target`, `DataLevel`), errors, JSON files and time-first names, logging, `Stopwatch` |
| [`etl/`](etl/) | the `Pipeline`, its contracts, the quality gates, Parquet storage, batch writing, the run manifest |
| [`infrastructure/`](infrastructure/) | connections to both databases, health checks, server state readers |

Inside, `etl` and `infrastructure` only use `core`, and `core` uses neither.

**How it connects outside:** imports no other reldoc package. Every other package uses it,
mostly `etl` (the domains and ingestion) and `core` (everything).

More: [docs/4-layers/framework.md](../../../docs/4-layers/framework.md)
