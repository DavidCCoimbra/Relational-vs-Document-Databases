# credits

The people domain: who acted in or worked on each movie, the rules for the main cast and the
directors, and how credits and people are stored in each database.

```mermaid
flowchart LR
    IN1(["entry: PipelineFactory<br/>adds the extractor and transformers"]):::entry
    IN2(["entry: MySQLSchema · MySQLLoadPlan<br/>(ingestion)"]):::entry
    IN3(["entry: MongoLoadPlan · verify<br/>(ingestion)"]):::entry

    Rules["CreditRules<br/>MAIN_CAST_SIZE · DIRECTOR_JOB"]
    Enums["enums<br/>CreditType · Gender"]

    subgraph etl
        Extractor["CreditsExtractor"]
        Build["BuildCreditsTransformer"]
        Parser["CreditsParser"]
        Embed["EmbedCreditsSubsetTransformer"]
    end

    subgraph mysql
        Tables["CreditsTables<br/>people, cast_credits, crew_credits"]
        Rows["CreditsRows"]
    end

    subgraph mongo
        Credits["CreditsCollection"]
        People["PeopleCollection"]
    end

    IN1 --> Extractor --> Build --> Embed
    Build --> Parser
    Build --> Enums
    Embed --> Rules
    Credits --> Enums
    IN2 --> Tables
    IN2 --> Rows
    IN3 --> Credits
    IN3 --> People

    Build --> OUT1(["exit: people, cast and crew tables"]):::exit
    Embed --> OUT2(["exit: movies with main_cast<br/>and directors"]):::exit
    Tables --> OUT3(["exit: MySQL tables"]):::exit
    Credits --> OUT4(["exit: credits and people<br/>documents + validators"]):::exit
    People --> OUT4

    classDef entry fill:#d6f5d6,stroke:#2e7d32
    classDef exit fill:#ffe0b2,stroke:#e65100
```

| Folder | Holds |
|---|---|
| [`etl/`](etl/) | extract the TMDB credits CSV, parse the cast and crew, embed the main cast and directors into each movie |
| [`mysql/`](mysql/) | the `people`, `cast_credits` and `crew_credits` tables and their rows |
| [`mongo/`](mongo/) | the `credits` and `people` collections |
| [`enums/`](enums/) | `CreditType` (cast or crew) and `Gender` |
| [`CreditRules.py`](CreditRules.py) | the rules shared by the ETL, the queries and verify |

**How it connects outside:** uses only `framework`. Used by `ingestion`, `workload`, `tuning`,
`benchmark` and `extras`; `CreditRules` keeps the movie page and the embedded cast in step.

More: [docs/4-layers/catalog-credits-ratings.md](../../../docs/4-layers/catalog-credits-ratings.md)
