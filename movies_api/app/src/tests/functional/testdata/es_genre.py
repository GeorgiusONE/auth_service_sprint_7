import datetime
import uuid

MAPPING_GENRES = {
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
            "name": {"type": "text", "analyzer": "ru_en"},
            "description": {"type": "text", "analyzer": "ru_en"},
            "last_change_date": {"type": "keyword", "index": False},
        },
    },
}

test_genres = [
    {
        "id": "d9b1aab4-4504-4862-8e48-98f8a7019c69",
        "name": "Drama",
        "description": "A genre of narrative fiction intended to be more serious than humorous in tone.",
        "last_change_date": "2023-07-20T10:00:00"
    },
    {
        "id": "5ace9d87-eb07-40d2-a716-825d7ddb0e90",
        "name": "Crime",
        "description": "A genre that revolves around the solution of a crime or the pursuit of a criminal.",
        "last_change_date": "2023-07-21T11:00:00"
    },
    {
        "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
        "name": "Comedy",
        "description": "A genre of fiction that consists of discourses or works intended to be humorous or amusing.",
        "last_change_date": "2023-07-22T12:00:00"
    }
]

test_genres_list = [{
        "id": str(uuid.uuid4()),
        "name": f"Genre {i}",
        "description": f"Description for genre {i}",
        "last_change_date": datetime.datetime.now().isoformat()
    } for i in range(10)]

test_genres_list.extend(test_genres)
