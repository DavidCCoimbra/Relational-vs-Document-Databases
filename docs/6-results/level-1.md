# Level 1: what each query and write costs

Session `2026_11_05_150749_level-1_0a66a68886fc` (Linux campaign, [machine](README.md#the-machine)).
30 measured runs per timing, each timing measured twice. Load: MySQL 21.6 s, MongoDB 4.0 s.
`verify` 13 of 13; R1–R10 the same answers in both databases, before and after.

## Median per call (ms)

| Op | MySQL before | MySQL after | MongoDB before | MongoDB after | Faster after |
|---|---|---|---|---|---|
| R1 genre + year | 4.20 | 1.29 | 10.06 | 0.65 | MongoDB 2.0× |
| R2 genre by average | 6.75 | 1.16 | 17.13 | 0.63 | MongoDB 1.8× |
| R3 top of genre | 4.17 | 2.38 | 11.09 | 1.39 | MongoDB 1.7× |
| R4 ratings per year | 29.20 | 29.37 | 61.77 | 59.17 | MySQL 2.0× |
| R5 user stats | 13.08 | 13.21 | 14.92 | 14.70 | MySQL 1.1× |
| R6 movie page | 1.72 | 1.35 | 0.47 | 0.45 | MongoDB 3.0× |
| R7 user history | 2.03 | 2.03 | 5.22 | 4.96 | MySQL 2.4× |
| R8 filmography | 2.11 | 2.13 | 120.11 | 3.34 | MySQL 1.6× |
| R9 genres near a point | 33.70 | 19.32 | 191.55 | 114.73 | MySQL 5.9× |
| R10 pairs near a point | 4794.14 | 430.12 | 266.34 | 189.75 | MongoDB 2.3× |
| W1 rate | 6.02 | 6.48 | 3.78 | 3.76 | MongoDB 1.7× |
| W2 change rating | 6.04 | 5.88 | 2.48 | 2.95 | MongoDB 2.0× |
| W3 delete rating | 6.03 | 5.90 | 1.97 | 2.56 | MongoDB 2.3× |
| W4 delete user | 5.91 | 5.93 | 2.03 | 2.21 | MongoDB 2.7× |

## Reading it

- **Where an index changes everything:** MongoDB's R8 (120 → 3.3 ms, `credits.person_id`, the
  index MySQL already had from its foreign key) and MySQL's R10 (4.8 s → 0.43 s, the spatial index
  lets it start from the users near the point instead of scanning all cast credits).
- **R4 and R5 do not change:** no kept index serves them (R4 reads every rating).
- **The embedded movie wins R6**; **the joins win R9** (MySQL's three joins over the ratings near
  the point against MongoDB's `$lookup` per rating); **R10 swaps them back**, see
  [queries](../5-databases/queries.md).
- **Repeats:** 55 of 56 medians within 10%; MongoDB's W2 before moved −15% (2.92 → 2.48 ms).
