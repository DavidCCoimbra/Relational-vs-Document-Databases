# bootstrap

Wires the concrete classes for each database in one place, so the commands and the
measurements ask for "a store" or "an index manager" and never build them.

```mermaid
flowchart LR
    IN1(["entry: with Workbench(settings)<br/>(commands, measurements)"]):::entry
    IN2(["entry: Bootstrap.create_store"]):::entry

    Workbench
    Base["EngineKitBase"]
    MyKit["MySQLEngineKit"]
    MoKit["MongoEngineKit"]

    IN1 --> Workbench
    IN2 --> Workbench
    Workbench -->|kits| MyKit
    Workbench -->|kits| MoKit
    MyKit --> Base
    MoKit --> Base
    Workbench -->|set_optimized| Catalog["tuning IndexCatalog<br/>KEPT groups"]
    Workbench -->|capture_plans| Finder["tuning PlanInputsFinder"]

    MyKit --> OUT1(["exit: store() → IProbedStore<br/>(workload)"]):::exit
    MyKit --> OUT2(["exit: index_manager · stored_average<br/>(tuning)"]):::exit
    MyKit --> OUT3(["exit: loader() → ILoader<br/>(ingestion)"]):::exit
    MyKit --> OUT4(["exit: plans · server_state"]):::exit
    MoKit --> OUT1
    MoKit --> OUT2
    MoKit --> OUT3
    MoKit --> OUT4

    classDef entry fill:#d6f5d6,stroke:#2e7d32
    classDef exit fill:#ffe0b2,stroke:#e65100
```

| Item | Holds |
|---|---|
| [`Workbench.py`](Workbench.py) | both kits with their connection pools; turns the optimized state on or off; closes everything on exit |
| [`abstracts/`](abstracts/) | `EngineKitBase`: what every kit gives (store, loader, index manager, stored average, plans, server state) |
| [`MySQLEngineKit.py`](MySQLEngineKit.py), [`MongoEngineKit.py`](MongoEngineKit.py) | the concrete classes for each database |
| [`Bootstrap.py`](Bootstrap.py) | a shortcut that builds one store from settings |

**How it connects outside:** uses `framework`, `ingestion`, `workload` and `tuning`. Used by
`console`, `benchmark` and `extras`. It is the only place that names concrete classes of both
databases together.

More: [docs/4-layers/console-and-bootstrap.md](../../../docs/4-layers/console-and-bootstrap.md)
