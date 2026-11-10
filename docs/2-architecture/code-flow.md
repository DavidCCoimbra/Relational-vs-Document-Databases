# Code flow: how a command crosses the modules

Each diagram follows one main path from the `make` target that starts it to the output it leaves
behind. All diagrams use the same convention: **entry** and **exit** are the rounded (stadium)
shapes; boxes are classes, with their package above the name.

```mermaid
flowchart LR
    IN(["entry: make target or input"]):::entry --> C["class<br/>package"] --> OUT(["exit: file, database state, exit code"]):::exit
    classDef entry fill:#d6f5d6,stroke:#2e7d32
    classDef exit fill:#ffe0b2,stroke:#e65100
```

## `make rebuild`: from raw files to two verified databases

```mermaid
flowchart TD
    IN(["entry: make rebuild<br/>reads data/raw/*.csv"]):::entry
    IN --> RESET["reset-databases, up, build<br/>make/setup.mk"]
    RESET --> ETL["ETLCommand<br/>console/data"]
    ETL --> WB["Workbench<br/>bootstrap"]
    ETL --> PF["PipelineFactory<br/>ingestion/pipeline"]
    PF --> P["Pipeline<br/>framework/etl"]
    P --> EX["TmdbExtractor, CreditsExtractor,<br/>MovieLensExtractor, CitiesExtractor<br/>catalog, credits, ratings"]
    EX --> RG["QualityGate raw<br/>framework/etl/quality"]
    RG --> TR["CleanMovies, SampleRatings, LocateUsers,<br/>BuildMovies, BuildCredits, EmbedCreditsSubset<br/>catalog, ratings, credits"]
    TR --> CG["QualityGate clean<br/>row count = data level"]
    CG --> PQ["ParquetStore<br/>data/clean/*.parquet"]
    PQ --> L["MySQLLoader, MongoLoader<br/>ingestion: prepare, load (timed), count"]
    L --> FIN["finish<br/>ANALYZE TABLE / planCacheClear"]
    FIN --> M1(["exit: data/manifests/time_etl_id.json"]):::exit
    FIN --> V["VerifyCommand<br/>console/data"]
    V --> DV["DatabaseVerifier<br/>MySQLVerifyReader + MongoVerifyReader"]
    DV --> M2(["exit: data/manifests/time_verify.json<br/>exit code 1 if a check fails"]):::exit
    classDef entry fill:#d6f5d6,stroke:#2e7d32
    classDef exit fill:#ffe0b2,stroke:#e65100
```

- [`ETLCommand`](../../src/reldoc/console/data/ETLCommand.py) opens a
  [`Workbench`](../../src/reldoc/bootstrap/Workbench.py) only to hand its engine and database to
  [`PipelineFactory`](../../src/reldoc/ingestion/pipeline/PipelineFactory.py). The factory is the
  only class that knows all three domains.
- [`Pipeline`](../../src/reldoc/framework/etl/pipeline/Pipeline.py) knows only contracts. The
  domain classes come in as `IExtractor`, `ITransformer` and `ILoader`.
- A gate failing, or wrong counts after a load, stops the run. The manifest is written anyway,
  with status `failed`.

## `make time`: one call at a time, both databases

```mermaid
flowchart TD
    IN(["entry: make time<br/>ARGS=--optimized for the after state"]):::entry
    IN --> TC["TimeCommand<br/>console/measure"]
    TC --> WB["Workbench<br/>MySQLEngineKit + MongoEngineKit"]
    TC --> QT["QueryTimingMeasurement<br/>benchmark/timing"]
    QT --> PIF["PlanInputsFinder<br/>tuning/plans: user, movie, person, center"]
    QT --> TS["TimedSteps<br/>R1–R10 via PlannedOperations, then W1–W4"]
    TS --> ST["MySQLMovieStore / MongoMovieStore<br/>reader, writer, probe"]
    ST --> DB[("MySQL / MongoDB")]
    QT --> MR["MeasurementReport<br/>benchmark/reporting"]
    MR --> OUT(["exit: data/manifests/time_time-100k.json<br/>median and p95 printed"]):::exit
    classDef entry fill:#d6f5d6,stroke:#2e7d32
    classDef exit fill:#ffe0b2,stroke:#e65100
```

- Each run alternates which database goes first. The reads run in a new order each run; the
  writes keep theirs. See [benchmark](../4-layers/benchmark.md).
- The writes use a reserved user that is deleted at the end, so a run leaves the data as it
  found it.

## `make answers`: proof that both give the same result

```mermaid
flowchart TD
    IN(["entry: make answers<br/>ARGS=--optimized"]):::entry
    IN --> AC["AnswersCommand<br/>console/measure"]
    AC --> QA["QueryAnswers<br/>benchmark/answers"]
    QA --> PO["PlannedOperations<br/>same inputs as time"]
    PO --> ST["MySQLMovieStore / MongoMovieStore"]
    ST --> PV["PlainValue<br/>dates as text, averages rounded"]
    PV --> AD["AnswerDto per query<br/>same or different"]
    AD --> AM["AnswersMarkdown"]
    AM --> O1(["exit: data/results/..._answers.md"]):::exit
    AD --> O2(["exit: data/manifests/time_answers-100k.json<br/>exit code 1 if any answer differs"]):::exit
    classDef entry fill:#d6f5d6,stroke:#2e7d32
    classDef exit fill:#ffe0b2,stroke:#e65100
```

[`QueryAnswers`](../../src/reldoc/benchmark/answers/QueryAnswers.py) calls the same
[`PlannedOperations`](../../src/reldoc/tuning/plans/PlannedOperations.py) as the timing, so what
is proven equal is exactly what is timed.

## `make optimize`: the final indexes and improvements

```mermaid
flowchart TD
    IN(["entry: make optimize<br/>ARGS=--off removes them"]):::entry
    IN --> OC["OptimizeCommand<br/>console/tuning"]
    OC --> SO["Workbench.set_optimized<br/>bootstrap"]
    SO --> IM["MySQLIndexManager / MongoIndexManager<br/>tuning/indexes: set_groups KEPT 1, 2, 5"]
    SO --> SA["MySQLStoredAverage / MongoStoredAverage<br/>tuning/average: apply"]
    IM --> RS["refresh_statistics<br/>ANALYZE TABLE in MySQL"]
    SA --> RS
    RS --> OUT(["exit: databases in the optimized state<br/>index sizes printed"]):::exit
    classDef entry fill:#d6f5d6,stroke:#2e7d32
    classDef exit fill:#ffe0b2,stroke:#e65100
```

- [`IndexCatalog`](../../src/reldoc/tuning/indexes/IndexCatalog.py) holds the groups. The managers
  only touch indexes whose name starts with `reldoc_`, never those of the schema.
- The improvements also change the code path: `time --optimized` builds the stores with
  `StoreImprovementsDto.all()`, so R2, R3 and R6 use the stored average and the single-query
  movie page.

## Read next

- [Component view](overview.md#component-view): the same classes, without the order.
- [Pipeline](../3-data-flow/pipeline.md): what each ETL stage does to the data.
