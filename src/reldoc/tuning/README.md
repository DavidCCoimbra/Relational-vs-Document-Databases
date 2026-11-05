# tuning

What each database needs to answer the workload faster: indexes, a stored average, and the plans
that show why.

```mermaid
flowchart LR
    IN1(["entry: Workbench.set_optimized<br/>make optimize"]):::entry
    IN2(["entry: kit.index_manager().set_groups<br/>make bench-indexes"]):::entry
    IN3(["entry: kit.plans(inputs)<br/>make plans"]):::entry

    subgraph indexes
        IndexCatalog["IndexCatalog<br/>groups 1–6, KEPT"]
        IIndexManager --> MySQLIndexManager & MongoIndexManager
        MySQLIndexManager & MongoIndexManager --> IndexCatalog
    end

    subgraph average
        IStoredAverage --> MySQLStoredAverage & MongoStoredAverage
    end

    subgraph plans
        PlanInputsFinder --> PlannedOperations
        IPlanCapture --> MySQLPlanCapture & MongoPlanCapture
        MySQLPlanCapture & MongoPlanCapture --> PlannedOperations
        MongoPlanCapture --> MongoCommandListener & MongoExplainSummary
    end

    IN1 --> IIndexManager & IStoredAverage
    IN2 --> IIndexManager
    IN3 --> IPlanCapture
    PlannedOperations --> W["workload stores"]

    MySQLIndexManager & MongoIndexManager --> OUT1(["exit: database state<br/>reldoc_* indexes, sizes"]):::exit
    MySQLStoredAverage & MongoStoredAverage --> OUT2(["exit: database state<br/>average_rating field and index"]):::exit
    MySQLPlanCapture & MongoPlanCapture --> OUT3(["exit: execution plans<br/>data/manifests"]):::exit

    classDef entry fill:#d6f5d6,stroke:#2e7d32
    classDef exit fill:#ffe0b2,stroke:#e65100
```

| Folder | Holds |
|---|---|
| [indexes/](indexes/) | the index groups by number, the kept ones, and one manager per database that sets them |
| [average/](average/) | the stored average: MySQL as a generated column, Mongo as a field the writes keep |
| [plans/](plans/) | the fixed inputs of R1–R10 (`PlanInputsFinder`), the calls (`PlannedOperations`) and the plan capture |

**How it connects outside:** it uses `workload` (stores, model, improvements), the Mongo
collections and `framework` connections. `bootstrap` (the engine kits and `Workbench`),
`benchmark` (timing, answers, states) and `console` use it. `PlannedOperations` is also the list
of operations that `time` and `answers` run.

More: [docs/4-layers/tuning.md](../../../docs/4-layers/tuning.md).
