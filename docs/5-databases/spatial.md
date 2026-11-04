# Spatial: the Point and R9

The professor asked for a point type with a spatial index, used in one big aggregation. Each
user has a location; R9 asks which genres the people within 100 km of a point rate best.

The data has no coordinates, so the ETL gives each user one: one of the 100 biggest GeoNames
cities, drawn by population, then a point a few km from its centre. Users gather around real
cities, which a query around a point can find
([../1-domain/datasets.md](../1-domain/datasets.md)).

## The two point types

| | MySQL | MongoDB |
|---|---|---|
| Type | `POINT SRID 4326` (WGS 84), `NOT NULL` | GeoJSON `{type: "Point", coordinates: [lon, lat]}` |
| Where | `users.location` | `users.location` and a **copy** in each rating |
| Validation | column type and SRID | `$jsonSchema`: `type` is `Point`, exactly 2 doubles |
| Index | `SPATIAL` on `users(location)` | `2dsphere` on `ratings(location)` |
| Code | [GeographicPoint.py](../../src/reldoc/ratings/mysql/GeographicPoint.py) | [GeoJsonPoint.py](../../src/reldoc/ratings/mongo/GeoJsonPoint.py) |

**Axis order.** For SRID 4326, MySQL's own order is latitude first; GeoJSON is longitude first.
`GeographicPoint` writes `axis-order=long-lat` on every conversion (`ST_GeomFromText`,
`ST_AsText`), so both databases hold and return (longitude, latitude). The verify compares
every user's location across the two.

## R9 in MySQL

Three joins: `users` → `ratings` → `movie_genres` → `genres`. The filter has two steps:

1. `ST_Within(u.location, ST_Buffer(center, radius × 1.02))`. The buffer is a polygon drawn
   inside the circle, so it is made 2% wider. This step only lets the spatial index skip the
   far users; it never decides.
2. `ST_Distance_Sphere(u.location, center) <= radius`: the exact distance on the sphere.

Then `GROUP BY` genre with `COUNT(*)`, `SUM(rating)` and `COUNT(DISTINCT user_id)`,
`HAVING COUNT(*) >= 5`, ordered by average. Code: `NEARBY_GENRES` in
[MySQLQueries.py](../../src/reldoc/workload/mysql/MySQLQueries.py).

## R9 in MongoDB

1. `$match` with `$geoWithin: {$centerSphere: [center, radius_km / 6370.986]}` on
   `ratings.location`, served by the `2dsphere` index.
2. `$lookup` of each rating's movie, projecting only `genres.name`.
3. `$unwind` the movie and its genres, then `$group` by genre (count, sum, `$addToSet` users),
   `$match` at least 5, `$project` the average and the number of users, `$sort`.

Code: `nearby_genres` in [MongoPipelines.py](../../src/reldoc/workload/mongo/MongoPipelines.py).

**The same circle.** `$centerSphere` takes a radius in radians, so the code divides by the
earth's radius. It uses **6370.986 km**, the sphere of MySQL's `ST_Distance_Sphere`, so both
databases draw exactly the same circle and count the same ratings
([NearbyGenresQuery.py](../../src/reldoc/workload/model/queries/NearbyGenresQuery.py)).

## Why ratings carry the location

The query is about ratings near a point. With the location only in `users`, MongoDB would
first find the users and then `$lookup` their ratings. Copying the user's location into each
rating lets R9 start from `ratings` with its own `2dsphere` index, so the users join disappears.
MySQL keeps one location per user and joins, as a normalised schema should.

The copy has costs:
- W1 reads the user's location before inserting the rating;
- the `2dsphere` index is updated on every rating write;
- a copy could go stale if a user moved.

Users never move in the workload. Even so, the verify check "rating locations match their
users" counts ratings whose copy differs from their user's location; it must be 0.

## Where the time goes

In level 1, 4442 ratings fall in the circle, spread over 3760 different movies. So MongoDB's
`$lookup` to read genres runs about one join per rating and dominates the pipeline (about 56 of
60 ms in the explain). Grouping by movie before the join was tried: it cuts only 15% of the
joins and gained nothing measurable, so the simpler pipeline stays. This is the cost of
keeping ratings apart from movies, and it is why MySQL wins R9 (about 8.5 ms vs 53 ms
optimized). See [../6-results/level-1.md](../6-results/level-1.md).

## Related

- [indexes.md](indexes.md) (group 5) · [queries.md](queries.md) · [data-model.md](data-model.md)
