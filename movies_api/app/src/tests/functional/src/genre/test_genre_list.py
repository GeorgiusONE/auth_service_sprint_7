import asyncio
import aiohttp
import pytest

from src.tests.functional.testdata.es_genre import MAPPING_GENRES, test_genres_list


@pytest.mark.parametrize(
    'query_data, expected_answer',
    [
        (
            {},
            {'status': 200, 'length': 13}  # 3 основных + 10 сгенерированных
        ),
    ]
)
@pytest.mark.asyncio
async def test_genre_list(es_write_genre_data, query_data, expected_answer):
    # 1. Генерируем данные для ES
    bulk_query: list[dict] = []
    for row in test_genres_list:
        data = {'_index': 'genres', '_id': row['id']}
        data.update({'_source': row})
        bulk_query.append(data)

    # 2. Загружаем данные в ES
    await es_write_genre_data(bulk_query, 'genres', MAPPING_GENRES)

    # Ждем немного, чтобы данные успели проиндексироваться
    await asyncio.sleep(0.1)

    # 3. Запрашиваем данные из ES по API
    async with aiohttp.ClientSession() as session:
        async with session.get('http://api:8000/api/v1/genres/', params=query_data) as resp:
            body = await resp.json()
            status = resp.status

    # 4. Проверяем ответ
    assert status == expected_answer['status']
    assert len(body) == expected_answer['length']
    
    # Проверяем структуру первого элемента
    if body:
        assert 'id' in body[0]
        assert 'name' in body[0]
