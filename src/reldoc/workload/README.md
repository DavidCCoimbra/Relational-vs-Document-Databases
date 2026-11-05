# workload

The reads (R1–R10) and writes (W1–W4) of the application, written once per database.

```mermaid
flowchart LR
    IN(["entry: IProbedStore methods<br/>search_movies, nearby_genres, rate_movie, …"]):::entry

    subgraph contracts
        IMovieReader --> IMovieStore
        IMovieWriter --> IMovieStore
        IMovieStore --> IProbedStore
        IStoreProbe --> IProbedStore
    end

    subgraph composition
        ComposedStoreBase
    end

    subgraph mysql
        MySQLMovieStore --> MySQLMovieReader & MySQLMovieWriter & MySQLStoreProbe
        MySQLMovieReader & MySQLMovieWriter --> MySQLQueries
        MySQLMovieReader --> MySQLRowMapper
        MySQLMovieWriter --> RetryPolicy & MySQLErrorCode
    end

    subgraph mongo
        MongoMovieStore --> MongoMovieReader & MongoMovieWriter & MongoStoreProbe
        MongoMovieReader --> MongoPipelines & MongoDocumentMapper
        MongoMovieWriter --> MongoPipelines & MongoDocumentFactory
    end

    subgraph model
        queries["queries: MovieSearchQuery, NearbyGenresQuery"]
        commands["commands: RateMovieCommand, AddMovieCommand"]
        results["results: *Dto"]
        values["Ids, Rating, GeoPoint"]
    end

    IN --> IProbedStore
    IProbedStore -.implemented by.-> ComposedStoreBase
    ComposedStoreBase --> MySQLMovieStore & MongoMovieStore
    mysql & mongo --> model
    mysql & mongo --> errors & improvements & concurrency
    mysql --> OUTR
    mongo --> OUTR
    MySQLMovieWriter & MongoMovieWriter --> OUTD

    OUTR(["exit: result DTOs<br/>MovieSummaryDto, NearbyGenreDto, UserStatsDto, …"]):::exit
    OUTD(["exit: database state<br/>ratings, users, movie and user totals"]):::exit

    classDef entry fill:#d6f5d6,stroke:#2e7d32
    classDef exit fill:#ffe0b2,stroke:#e65100
```

| Folder | Holds |
|---|---|
| [contracts/](contracts/) | the interfaces every caller uses: reader, writer, probe and the store that joins them |
| [composition/](composition/) | `ComposedStoreBase`: one store made of a reader, a writer and a probe |
| [mysql/](mysql/) | SQL statements, row mapping, retries on deadlocks, error codes |
| [mongo/](mongo/) | aggregation pipelines, documents in and out, transactions |
| [model/](model/) | the values, queries, commands and result DTOs both sides share |
| [improvements/](improvements/) | which improvements a store uses (stored average, one-query movie page) |
| [concurrency/](concurrency/) | `ConflictCounter`: retried transactions, counted |
| [errors/](errors/) | the same errors from both databases: not found, duplicate, invalid value |

**How it connects outside:** it uses `framework` (connections) and the `catalog`, `credits` and
`ratings` schemas; `bootstrap` builds its stores, and `tuning`, `benchmark` and `console` call
them.

More: [docs/4-layers/workload.md](../../../docs/4-layers/workload.md).
