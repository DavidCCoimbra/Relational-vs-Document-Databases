"""The credits in MongoDB.

What: the `people` and `credits` collections, their `$jsonSchema` validators and the conversion
of the Parquet tables into documents.
Why: cast and crew share one `credits` collection, told apart by `type`, while the movie
document already embeds the subset the movie page needs.

- `PeopleCollection`: one document per person.
- `CreditsCollection`: one document per credit, cast or crew.
- `CreditType`: cast or crew.
"""
