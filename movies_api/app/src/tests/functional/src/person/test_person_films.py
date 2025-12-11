import uuid
import aiohttp
import pytest

from src.tests.functional.testdata.es_person import MAPPING_PERSONS, test_persons_list
from src.tests.functional.testdata.es_film import MAPPING_MOVIES, test_movies_list


@pytest.mark.parametrize(
    'query_data, expected_answer',
    [
        (
            {'person_id': 'eaa54347-65f8-4ecf-b834-87bb4c15f949'},
            {'status': 200, 'length': 3}  # Morgan Freeman в 3 фильмах
        ),
        (
            {'person_id': '78072bd2-8b6e-44ba-8df0-54b6ae2b1671'},
            {'status': 200, 'length': 3}  # Tim Robbins в 3 фильмах
        ),
        (
            {'person_id': str(uuid.uuid4())},
            {'status': 404, 'detail': 'films not found'}
        )
    ]
)
@pytest.mark.asyncio
async def test_person_films(es_write_person_data, es_write_film_data, query_data, expected_answer):
    # 1. Генерируем данные персон для ES
    bulk_query_persons: list[dict] = []
    for row in test_persons_list:
        data = {'_index': 'persons', '_id': row['id']}
        data.update({'_source': row})
        bulk_query_persons.append(data)

    # 2. Генерируем данные фильмов для ES
    bulk_query_movies: list[dict] = []
    for row in test_movies_list:
        data = {'_index': 'movies', '_id': row['id']}
        data.update({'_source': row})
        bulk_query_movies.append(data)

    # 3. Загружаем данные в ES
    await es_write_person_data(bulk_query_persons, 'persons', MAPPING_PERSONS)
    await es_write_film_data(bulk_query_movies, 'movies', MAPPING_MOVIES)

    # 4. Запрашиваем данные из ES по API
    async with aiohttp.ClientSession() as session:
        url = f'http://api:8000/api/v1/persons/{query_data["person_id"]}/film'
        async with session.get(url) as resp:
            body = await resp.json()
            status = resp.status

    # 5. Проверяем ответ
    assert status == expected_answer['status']

    if status == 200:
        assert len(body) == expected_answer['length']
        # Проверяем структуру первого элемента
        if body:
            assert 'id' in body[0]
            assert 'title' in body[0]
            assert 'imdb_rating' in body[0]
    else:
        assert 'detail' in body
        assert body['detail'] == expected_answer['detail']
