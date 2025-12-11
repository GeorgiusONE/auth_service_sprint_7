import uuid
import aiohttp
import pytest

from src.tests.functional.testdata.es_genre import MAPPING_GENRES, test_genres_list


@pytest.mark.parametrize(
    'query_data, expected_answer',
    [
        (
            {'genre_id': 'd9b1aab4-4504-4862-8e48-98f8a7019c69'},
            {'status': 200, 'genre_uuid': 'd9b1aab4-4504-4862-8e48-98f8a7019c69'}
        ),
        (
            {'genre_id': str(uuid.uuid4())},
            {'status': 404, 'detail': 'genre not found'}
        )
    ]
)
@pytest.mark.asyncio
async def test_genre_detail(es_write_genre_data, query_data, expected_answer):
    # 1. Генерируем данные для ES
    bulk_query: list[dict] = []
    for row in test_genres_list:
        data = {'_index': 'genres', '_id': row['id']}
        data.update({'_source': row})
        bulk_query.append(data)

    # 2. Загружаем данные в ES
    await es_write_genre_data(bulk_query, 'genres', MAPPING_GENRES)

    # 3. Запрашиваем данные из ES по API
    async with aiohttp.ClientSession() as session:
        url = f'http://api:8000/api/v1/genres/{query_data["genre_id"]}'
        async with session.get(url) as resp:
            body = await resp.json()
            status = resp.status

    # 4. Проверяем ответ
    assert status == expected_answer['status']

    if status == 200:
        assert body['id'] == expected_answer['genre_uuid']
        assert 'name' in body
        assert 'description' in body
    else:
        assert 'detail' in body
        assert body['detail'] == expected_answer['detail']
