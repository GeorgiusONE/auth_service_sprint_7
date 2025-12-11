import datetime
import uuid

import aiohttp
import pytest
from elasticsearch import AsyncElasticsearch
from elasticsearch.helpers import async_bulk

from src.tests.functional.settings import settings
from src.tests.functional.testdata.es_film import MAPPING_MOVIES, test_movies_list


@pytest.mark.parametrize(
    'query_data, expected_answer',
    [
        (
                {'page_size': 10, 'page_number': 0},
                {'status': 200, 'length': 10, 'first_uuid': 'b31592e5-673d-46dc-a561-9446438aea0f'}
        ),
        (
                {'sort': 'imdb_rating', 'page_size': 10, 'page_number': 0},
                {'status': 200, 'length': 10, 'first_uuid': '174cf3ad-7126-4027-a6bf-558069c9a14b'}
        ),
        (
                {'sort': 'error'},
                {'status': 404, 'detail': 'films not found'}
        ),
        (
                {'genres': 'd9b1aab4-4504-4862-8e48-98f8a7019c69'},
                {'status': 200, 'length': 3, 'first_uuid': 'b31592e5-673d-46dc-a561-9446438aea0f'}
        ),
        (
                {'genres': str(uuid.uuid4())},
                {'status': 404, 'detail': 'films not found'}
        ),
        (
                {'sort': 'imdb_rating', 'genres': 'd9b1aab4-4504-4862-8e48-98f8a7019c69'},
                {'status': 200, 'length': 3, 'first_uuid': '174cf3ad-7126-4027-a6bf-558069c9a14b'}
        )
    ]
)
@pytest.mark.asyncio
async def test_list_film(es_write_film_data, query_data, expected_answer):
    # 1. Генерируем данные для ES
    bulk_query: list[dict] = []
    for row in test_movies_list:
        data = {'_index': 'movies', '_id': row['id']}
        data.update({'_source': row})
        bulk_query.append(data)

    # 2. Загружаем данные в ES
    await es_write_film_data(bulk_query, 'movies', MAPPING_MOVIES)

    # 3. Запрашиваем данные из ES по API
    async with aiohttp.ClientSession() as session:
        async with session.get('http://api:8000/api/v1/films/', params=query_data) as resp:
            body = await resp.json()
            headers = resp.headers
            status = resp.status

    # 4. Проверяем ответ
    assert status == expected_answer['status']

    if status == 200:
        assert status == expected_answer['status']
        assert len(body) == expected_answer['length']
        assert body[0].get('id') == expected_answer['first_uuid']
    else:
        assert 'detail' in body
        assert body['detail'] == expected_answer['detail']