import datetime
import uuid

MAPPING_MOVIES = {
    "settings": {
        "refresh_interval": "1s",
        "analysis": {
            "filter": {
                "english_stop": {"type": "stop", "stopwords": "_english_"},
                "english_stemmer": {"type": "stemmer", "language": "english"},
                "english_possessive_stemmer": {"type": "stemmer", "language": "possessive_english"},
                "russian_stop": {"type": "stop", "stopwords": "_russian_"},
                "russian_stemmer": {"type": "stemmer", "language": "russian"},
            },
            "analyzer": {
                "ru_en": {
                    "tokenizer": "standard",
                    "filter": [
                        "lowercase",
                        "english_stop",
                        "english_stemmer",
                        "english_possessive_stemmer",
                        "russian_stop",
                        "russian_stemmer",
                    ],
                }
            },
        },
    },
    "mappings": {
        "dynamic": "strict",
        "properties": {
            "id": {"type": "keyword"},
            "imdb_rating": {"type": "float"},
            "genres": {
                "type": "nested",
                "dynamic": "strict",
                "properties": {
                    "id": {"type": "keyword"},
                    "name": {"type": "text", "analyzer": "ru_en"}
                },
            },
            "title": {
                "type": "text",
                "analyzer": "ru_en",
                "fields": {
                    "raw": {"type": "keyword"}
                },
            },
            "description": {"type": "text", "analyzer": "ru_en"},
            "directors_names": {"type": "text", "analyzer": "ru_en"},
            "actors_names": {"type": "text", "analyzer": "ru_en"},
            "writers_names": {"type": "text", "analyzer": "ru_en"},
            "directors": {
                "type": "nested",
                "dynamic": "strict",
                "properties": {
                    "id": {"type": "keyword"},
                    "name": {"type": "text", "analyzer": "ru_en"}
                },
            },
            "actors": {
                "type": "nested",
                "dynamic": "strict",
                "properties": {
                    "id": {"type": "keyword"},
                    "name": {"type": "text", "analyzer": "ru_en"}
                },
            },
            "writers": {
                "type": "nested",
                "dynamic": "strict",
                "properties": {
                    "id": {"type": "keyword"},
                    "name": {"type": "text", "analyzer": "ru_en"}
                },
            },
            "last_change_date": {"type": "keyword", "index": False},
        },
    },
}

test_movies = [
    {
        "id": "b31592e5-673d-46dc-a561-9446438aea0f",
        "imdb_rating": 8.7,
        "genres": [
            {"id": "d9b1aab4-4504-4862-8e48-98f8a7019c69", "name": "drama"},
            {"id": "5ace9d87-eb07-40d2-a716-825d7ddb0e90", "name": "crime"},
        ],
        "title": "The Shawshank Redemption",
        "description": "Two imprisoned men bond over a number of years, finding solace and eventual redemption through acts of common decency.",
        "directors_names": "Frank Darabont",
        "actors_names": "Tim Robbins, Morgan Freeman",
        "writers_names": "Frank Darabont",
        "directors": [
            {"id": "b1b0eb24-465b-4fba-967a-1f38ecc9fbc8", "name": "Frank Darabont"}
        ],
        "actors": [
            {"id": "78072bd2-8b6e-44ba-8df0-54b6ae2b1671", "name": "Tim Robbins"},
            {"id": "eaa54347-65f8-4ecf-b834-87bb4c15f949", "name": "Morgan Freeman"}
        ],
        "writers": [
            {"id": "b1b0eb24-465b-4fba-967a-1f38ecc9fbc8", "name": "Frank Darabont"}
        ],
        "last_change_date": "2023-07-20T10:00:00"
    },
    {
        "id": "6f822a92-7b51-4753-8d00-ecfedf98a937",
        "imdb_rating": 7.9,
        "genres": [
            {"id": "d9b1aab4-4504-4862-8e48-98f8a7019c69", "name": "drama"},
            {"id": "5ace9d87-eb07-40d2-a716-825d7ddb0e90", "name": "crime"},
        ],
        "title": "Interstellar",
        "description": "A team of explorers travel through a wormhole in space in an attempt to ensure humanity’s survival.",
        "directors_names": "Frank Darabont",
        "actors_names": "Tim Robbins, Morgan Freeman",
        "writers_names": "Frank Darabont",
        "directors": [
            {"id": "b1b0eb24-465b-4fba-967a-1f38ecc9fbc8", "name": "Frank Darabont"}
        ],
        "actors": [
            {"id": "78072bd2-8b6e-44ba-8df0-54b6ae2b1671", "name": "Tim Robbins"},
            {"id": "eaa54347-65f8-4ecf-b834-87bb4c15f949", "name": "Morgan Freeman"}
        ],
        "writers": [
            {"id": "b1b0eb24-465b-4fba-967a-1f38ecc9fbc8", "name": "Frank Darabont"}
        ],
        "last_change_date": "2023-07-21T12:00:00"
    },
    {
        "id": "174cf3ad-7126-4027-a6bf-558069c9a14b",
        "imdb_rating": 0.1,
        "genres": [
            {"id": "d9b1aab4-4504-4862-8e48-98f8a7019c69", "name": "drama"},
            {"id": "5ace9d87-eb07-40d2-a716-825d7ddb0e90", "name": "crime"},
        ],
        "title": "The Big Lebowski",
        "description": "A laid-back bowler is mistaken for a millionaire, and he seeks restitution for a ruined rug in this cult comedy.",
        "directors_names": "Frank Darabont",
        "actors_names": "Tim Robbins, Morgan Freeman",
        "writers_names": "Frank Darabont",
        "directors": [
            {"id": "b1b0eb24-465b-4fba-967a-1f38ecc9fbc8", "name": "Frank Darabont"}
        ],
        "actors": [
            {"id": "78072bd2-8b6e-44ba-8df0-54b6ae2b1671", "name": "Tim Robbins"},
            {"id": "eaa54347-65f8-4ecf-b834-87bb4c15f949", "name": "Morgan Freeman"}
        ],
        "writers": [
            {"id": "b1b0eb24-465b-4fba-967a-1f38ecc9fbc8", "name": "Frank Darabont"}
        ],
        "last_change_date": "2023-07-22T09:00:00"
    }
]

test_movies_list = [{
        "id": str(uuid.uuid4()),
        "imdb_rating": 6.5,
        "genres": [
            {"id": str(uuid.uuid4()), "name": "comedy"}
        ],
        "title": "The Big Lebowski",
        "description": "A laid-back bowler is mistaken for a millionaire, and he seeks restitution for a ruined rug in this cult comedy.",
        "directors_names": "Joel Coen, Ethan Coen",
        "actors_names": "Jeff Bridges, John Goodman",
        "writers_names": "Joel Coen, Ethan Coen",
        "directors": [
            {"id": str(uuid.uuid4()), "name": "Joel Coen"},
            {"id": str(uuid.uuid4()), "name": "Ethan Coen"}
        ],
        "actors": [
            {"id": str(uuid.uuid4()), "name": "Jeff Bridges"},
            {"id": str(uuid.uuid4()), "name": "John Goodman"}
        ],
        "writers": [
            {"id": str(uuid.uuid4()), "name": "Joel Coen"},
            {"id": str(uuid.uuid4()), "name": "Ethan Coen"}
        ],
        "last_change_date": datetime.datetime.now().isoformat()
    } for _ in range(60)]

test_movies_list.extend(test_movies)
