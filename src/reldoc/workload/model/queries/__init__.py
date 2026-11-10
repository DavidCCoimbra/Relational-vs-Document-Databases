"""What a search asks for.

- `MovieSearchQuery`: the filters of R1 and R2, all optional, validated when created.
- `MovieSort`: by release date or by average rating.
- `NearbyGenresQuery`: the point, radius and minimum ratings of R9.
- `NearbyPairsQuery`: the same circle for R10, with a limit.

Its supporting types live in `abstracts/` and `enums/`.
"""
