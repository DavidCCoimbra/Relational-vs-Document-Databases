# ratings

The users and ratings domain: samples the MovieLens ratings, links them to TMDB movies, gives
each user a location near a big city, and says how users and ratings are stored in each
database.

```mermaid
flowchart LR
    IN1(["entry: PipelineFactory<br/>adds the extractors and transformers"]):::entry
    IN2(["entry: MySQLSchema · MySQLLoadPlan<br/>(ingestion)"]):::entry
    IN3(["entry: MongoLoadPlan · verify<br/>(ingestion)"]):::entry

    subgraph etl
        ML["MovieLensExtractor"]
        Cities["CitiesExtractor"]
        Sample["SampleRatingsTransformer"]
        Sampler["UserSampler"]
        Linker["RatingLinker"]
        Locate["LocateUsersTransformer"]
    end

    subgraph mysql
        Tables["RatingsTables<br/>users, ratings"]
        Rows["RatingsRows"]
        GP["GeographicPoint<br/>POINT SRID 4326"]
    end

    subgraph mongo
        Users["UsersCollection"]
        Ratings["RatingsCollection"]
        GJ["GeoJsonPoint"]
    end

    IN1 --> ML --> Sample
    Sample --> Sampler
    Sample --> Linker
    IN1 --> Cities --> Locate
    Sample --> Locate
    IN2 --> Tables --> GP
    IN2 --> Rows
    IN3 --> Users --> GJ
    IN3 --> Ratings --> GJ

    Locate --> OUT1(["exit: users with longitude and latitude,<br/>sampled ratings"]):::exit
    Tables --> OUT2(["exit: MySQL tables"]):::exit
    Users --> OUT3(["exit: users and ratings documents<br/>+ validators"]):::exit
    Ratings --> OUT3

    classDef entry fill:#d6f5d6,stroke:#2e7d32
    classDef exit fill:#ffe0b2,stroke:#e65100
```

| Folder | Holds |
|---|---|
| [`etl/`](etl/) | extract MovieLens and the cities, sample the ratings to the data level, link them to TMDB, place each user |
| [`mysql/`](mysql/) | the `users` and `ratings` tables, their rows, the `POINT` column type |
| [`mongo/`](mongo/) | the `users` and `ratings` collections and the GeoJSON point schema; each rating keeps a copy of its user's location |

**How it connects outside:** uses only `framework`. Used by `ingestion`, `workload`, `tuning`
and `extras`.

More: [docs/4-layers/catalog-credits-ratings.md](../../../docs/4-layers/catalog-credits-ratings.md)
