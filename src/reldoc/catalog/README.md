# catalog

The movies domain: reads the TMDB metadata, cleans it and says how a movie is stored in each
database.

```mermaid
flowchart LR
    IN1(["entry: PipelineFactory<br/>adds the extractor and transformers"]):::entry
    IN2(["entry: MySQLSchema · MySQLLoadPlan<br/>(ingestion)"]):::entry
    IN3(["entry: MongoLoadPlan · verify<br/>(ingestion)"]):::entry

    subgraph etl
        Extractor["TmdbExtractor"]
        Clean["CleanMoviesTransformer"]
        Build["BuildMoviesTransformer"]
        Parser["TmdbCellParser"]
    end

    subgraph mysql
        Tables["CatalogTables<br/>movies, genres, companies,<br/>keywords, collections + link tables"]
        Rows["CatalogRows"]
    end

    subgraph mongo
        Movies["MoviesCollection<br/>schema + plan"]
    end

    IN1 --> Extractor --> Clean --> Build
    Build --> Parser
    IN2 --> Tables
    IN2 --> Rows
    IN3 --> Movies

    Build --> OUT1(["exit: movies and dictionary tables<br/>(TableSet)"]):::exit
    Tables --> OUT2(["exit: MySQL tables"]):::exit
    Rows --> OUT3(["exit: rows per table<br/>(TablePlanDto)"]):::exit
    Movies --> OUT4(["exit: movies documents<br/>+ validator"]):::exit

    classDef entry fill:#d6f5d6,stroke:#2e7d32
    classDef exit fill:#ffe0b2,stroke:#e65100
```

| Folder | Holds |
|---|---|
| [`etl/`](etl/) | extract the TMDB CSV, clean the movies, build the movie and dictionary tables |
| [`mysql/`](mysql/) | the catalog tables and the rows to insert into them |
| [`mongo/`](mongo/) | the `movies` collection: its `$jsonSchema` and the documents to insert |

The embedded cast and directors are added to each movie by `credits`
(`EmbedCreditsSubsetTransformer`), not here.

**How it connects outside:** uses only `framework` (`etl` contracts, `infrastructure` for the
MySQL metadata). Used by `ingestion`, `workload`, `tuning` and `extras`.

More: [docs/4-layers/catalog-credits-ratings.md](../../../docs/4-layers/catalog-credits-ratings.md)
