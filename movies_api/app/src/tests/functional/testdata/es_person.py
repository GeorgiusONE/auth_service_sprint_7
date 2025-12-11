import datetime
import uuid

MAPPING_PERSONS = {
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
            "full_name": {"type": "text", "analyzer": "ru_en"},
            "films": {
                "type": "nested",
                "dynamic": "strict",
                "properties": {
                    "uuid": {"type": "keyword"},
                    "roles": {"type": "keyword"}
                },
            },
            "last_change_date": {"type": "keyword", "index": False},
        },
    },
}

test_persons = [
    {
        "id": "eaa54347-65f8-4ecf-b834-87bb4c15f949",
        "full_name": "Morgan Freeman",
        "films": [
            {"uuid": "b31592e5-673d-46dc-a561-9446438aea0f", "roles": "actor"},
            {"uuid": "6f822a92-7b51-4753-8d00-ecfedf98a937", "roles": "actor"},
            {"uuid": "174cf3ad-7126-4027-a6bf-558069c9a14b", "roles": "actor"}
        ],
        "last_change_date": "2023-07-20T10:00:00"
    },
    {
        "id": "78072bd2-8b6e-44ba-8df0-54b6ae2b1671",
        "full_name": "Tim Robbins",
        "films": [
            {"uuid": "b31592e5-673d-46dc-a561-9446438aea0f", "roles": "actor"},
            {"uuid": "6f822a92-7b51-4753-8d00-ecfedf98a937", "roles": "actor"},
            {"uuid": "174cf3ad-7126-4027-a6bf-558069c9a14b", "roles": "actor"}
        ],
        "last_change_date": "2023-07-21T11:00:00"
    },
    {
        "id": "b1b0eb24-465b-4fba-967a-1f38ecc9fbc8",
        "full_name": "Frank Darabont",
        "films": [
            {"uuid": "b31592e5-673d-46dc-a561-9446438aea0f", "roles": "director, writer"},
            {"uuid": "6f822a92-7b51-4753-8d00-ecfedf98a937", "roles": "director, writer"}
        ],
        "last_change_date": "2023-07-22T12:00:00"
    }
]

test_persons_list = [{
        "id": str(uuid.uuid4()),
        "full_name": f"Person {i}",
        "films": [
            {"uuid": str(uuid.uuid4()), "roles": "actor"}
        ],
        "last_change_date": datetime.datetime.now().isoformat()
    } for i in range(20)]

test_persons_list.extend(test_persons)
