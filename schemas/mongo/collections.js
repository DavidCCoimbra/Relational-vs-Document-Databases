// Generated from the collections in the code. Do not edit by hand.
// It drops and recreates the five collections: run it on an empty database.
// Run with: mongosh <connection string> collections.js

db.getCollection("movies").drop();
db.createCollection("movies", {
  "validator": {
    "$jsonSchema": {
      "bsonType": "object",
      "additionalProperties": false,
      "required": [
        "_id",
        "title",
        "rating_count",
        "rating_sum",
        "genres",
        "companies",
        "keywords",
        "main_cast",
        "directors"
      ],
      "properties": {
        "_id": {
          "bsonType": "int"
        },
        "movielens_id": {
          "bsonType": "int"
        },
        "imdb_id": {
          "bsonType": "string"
        },
        "title": {
          "bsonType": "string"
        },
        "original_title": {
          "bsonType": "string"
        },
        "original_language": {
          "bsonType": "string"
        },
        "release_date": {
          "bsonType": "date"
        },
        "status": {
          "bsonType": "string"
        },
        "runtime": {
          "bsonType": "int",
          "minimum": 1
        },
        "budget": {
          "bsonType": "long",
          "minimum": 1
        },
        "revenue": {
          "bsonType": "long",
          "minimum": 1
        },
        "overview": {
          "bsonType": "string"
        },
        "tagline": {
          "bsonType": "string"
        },
        "homepage": {
          "bsonType": "string"
        },
        "poster_path": {
          "bsonType": "string"
        },
        "adult": {
          "bsonType": "bool"
        },
        "tmdb_vote_average": {
          "bsonType": "double"
        },
        "tmdb_vote_count": {
          "bsonType": "int"
        },
        "tmdb_popularity": {
          "bsonType": "double"
        },
        "rating_count": {
          "bsonType": "int",
          "minimum": 0
        },
        "rating_sum": {
          "bsonType": "double",
          "minimum": 0
        },
        "collection": {
          "bsonType": "object",
          "required": [
            "id",
            "name"
          ]
        },
        "genres": {
          "bsonType": "array"
        },
        "companies": {
          "bsonType": "array"
        },
        "keywords": {
          "bsonType": "array"
        },
        "main_cast": {
          "bsonType": "array",
          "maxItems": 10
        },
        "directors": {
          "bsonType": "array"
        }
      }
    }
  },
  "validationLevel": "strict",
  "validationAction": "error"
});

db.getCollection("users").drop();
db.createCollection("users", {
  "validator": {
    "$jsonSchema": {
      "bsonType": "object",
      "additionalProperties": false,
      "required": [
        "_id",
        "rating_count",
        "rating_sum",
        "location"
      ],
      "properties": {
        "_id": {
          "bsonType": "int"
        },
        "rating_count": {
          "bsonType": "int",
          "minimum": 0
        },
        "rating_sum": {
          "bsonType": "double",
          "minimum": 0
        },
        "location": {
          "bsonType": "object",
          "additionalProperties": false,
          "required": [
            "type",
            "coordinates"
          ],
          "properties": {
            "type": {
              "enum": [
                "Point"
              ]
            },
            "coordinates": {
              "bsonType": "array",
              "minItems": 2,
              "maxItems": 2,
              "items": {
                "bsonType": "double"
              }
            }
          }
        }
      }
    }
  },
  "validationLevel": "strict",
  "validationAction": "error"
});

db.getCollection("ratings").drop();
db.createCollection("ratings", {
  "validator": {
    "$jsonSchema": {
      "bsonType": "object",
      "additionalProperties": false,
      "required": [
        "_id",
        "rating",
        "rated_at",
        "location"
      ],
      "properties": {
        "_id": {
          "bsonType": "object",
          "additionalProperties": false,
          "required": [
            "user_id",
            "movie_id"
          ],
          "properties": {
            "user_id": {
              "bsonType": "int"
            },
            "movie_id": {
              "bsonType": "int"
            }
          }
        },
        "rating": {
          "bsonType": "double",
          "minimum": 0.5,
          "maximum": 5,
          "multipleOf": 0.5
        },
        "rated_at": {
          "bsonType": "date"
        },
        "location": {
          "bsonType": "object",
          "additionalProperties": false,
          "required": [
            "type",
            "coordinates"
          ],
          "properties": {
            "type": {
              "enum": [
                "Point"
              ]
            },
            "coordinates": {
              "bsonType": "array",
              "minItems": 2,
              "maxItems": 2,
              "items": {
                "bsonType": "double"
              }
            }
          }
        }
      }
    }
  },
  "validationLevel": "strict",
  "validationAction": "error"
});

db.getCollection("credits").drop();
db.createCollection("credits", {
  "validator": {
    "$jsonSchema": {
      "bsonType": "object",
      "additionalProperties": false,
      "required": [
        "_id",
        "movie_id",
        "person_id",
        "type"
      ],
      "properties": {
        "_id": {
          "bsonType": "string"
        },
        "movie_id": {
          "bsonType": "int"
        },
        "person_id": {
          "bsonType": "int"
        },
        "type": {
          "enum": [
            "cast",
            "crew"
          ]
        },
        "character": {
          "bsonType": "string"
        },
        "order": {
          "bsonType": "int"
        },
        "department": {
          "bsonType": "string"
        },
        "job": {
          "bsonType": "string"
        }
      }
    }
  },
  "validationLevel": "strict",
  "validationAction": "error"
});

db.getCollection("people").drop();
db.createCollection("people", {
  "validator": {
    "$jsonSchema": {
      "bsonType": "object",
      "additionalProperties": false,
      "required": [
        "_id",
        "name"
      ],
      "properties": {
        "_id": {
          "bsonType": "int"
        },
        "name": {
          "bsonType": "string"
        },
        "gender": {
          "enum": [
            1,
            2
          ]
        }
      }
    }
  },
  "validationLevel": "strict",
  "validationAction": "error"
});
