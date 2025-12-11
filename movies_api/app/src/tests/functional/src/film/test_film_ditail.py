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
                {'film_id': 'b31592e5-673d-46dc-a561-9446438aea0f'},
                {'status': 200, 'film_uuid': 'b31592e5-673d-46dc-a561-9446438aea0f'}
        ),
        (
                {'film_id': str(uuid.uuid4())},
                {'status': 404, 'detail': 'film not founds'}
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
    async with aiohttp.ClientSession() as session:  # Сессия закроется автоматически
        async with session.get(f'http://api:8000/api/v1/films/{query_data['film_id']}') as resp:
            body = await resp.json()
            headers = resp.headers
            status = resp.status

    # 4. Проверяем ответ
    assert status == expected_answer['status']

    if status == 200:
        assert body['id'] == expected_answer['film_uuid']
    else:
        assert 'detail' in body
        assert body['detail'] == expected_answer['detail']