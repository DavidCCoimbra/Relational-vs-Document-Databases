# ingestion

Puts the three domains into one ETL run, loads the clean data into both databases and proves
they hold the same content.

```mermaid
flowchart LR
    IN1(["entry: ETLCommand<br/>make rebuild · make load"]):::entry
    IN2(["entry: VerifyCommand<br/>make verify"]):::entry
    IN3(["entry: engine kits ask for a loader<br/>(bootstrap)"]):::entry

    subgraph pipeline
        Factory["PipelineFactory"]
    end

    subgraph batch
        Base["BatchLoaderBase<br/>prepare · load · finish"]
        PlanBase["LoadPlanBase"]
    end

    subgraph mysql
        MyLoader["MySQLLoader"]
        MyPlan["MySQLLoadPlan"]
        Schema["MySQLSchema"]
    end

    subgraph mongo
        MoLoader["MongoLoader"]
        MoPlan["MongoLoadPlan"]
    end

    subgraph verify
        Verifier["DatabaseVerifier"]
        MyRead["MySQLVerifyReader"]
        MoRead["MongoVerifyReader"]
    end

    Domains["catalog · credits · ratings<br/>extractors, transformers,<br/>tables, collections"]
    Pipe["framework Pipeline"]

    IN1 --> Factory
    Factory -->|domain ETL steps| Domains
    Factory --> Pipe
    Factory --> MyLoader
    Factory --> MoLoader
    IN3 --> MyLoader
    IN3 --> MoLoader
    MyLoader --> Base
    MoLoader --> Base
    MyLoader --> MyPlan --> PlanBase
    MyLoader --> Schema
    MoLoader --> MoPlan --> PlanBase
    MyPlan --> Domains
    MoPlan --> Domains
    Schema --> Domains
    IN2 --> Verifier
    Verifier --> MyRead
    Verifier --> MoRead

    Pipe --> OUT1(["exit: ETL manifest JSON"]):::exit
    MyLoader --> OUT2(["exit: loaded MySQL<br/>after ANALYZE TABLE"]):::exit
    MoLoader --> OUT3(["exit: loaded MongoDB<br/>with plan cache cleared"]):::exit
    Verifier --> OUT4(["exit: VerifyReportDto<br/>verify JSON"]):::exit

    classDef entry fill:#d6f5d6,stroke:#2e7d32
    classDef exit fill:#ffe0b2,stroke:#e65100
```

| Folder | Holds |
|---|---|
| [`pipeline/`](pipeline/) | `PipelineFactory`: the extractors, transformers, gates and loaders of one run |
| [`batch/`](batch/) | what both loaders share: the schema step, batches by dependency level, `finish` |
| [`mysql/`](mysql/) | `MySQLLoader`, its load plan, the schema of all tables, bulk-load options |
| [`mongo/`](mongo/) | `MongoLoader` and its load plan |
| [`verify/`](verify/) | `DatabaseVerifier` and one reader per database |

**How it connects outside:** uses `framework`, `catalog`, `credits` and `ratings`. Used by
`console` (the data commands), `bootstrap` (the engine kits) and `extras`.

More: [docs/4-layers/ingestion.md](../../../docs/4-layers/ingestion.md)
