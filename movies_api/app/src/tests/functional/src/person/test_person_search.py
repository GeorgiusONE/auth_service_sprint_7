import uuid
import aiohttp
import pytest

from src.tests.functional.testdata.es_person import MAPPING_PERSONS, test_persons_list


@pytest.mark.parametrize(
    'query_data, expected_answer',
    [
        (
            {'query': 'Morgan Freeman', 'page_size': 10, 'page_number': 0},
            {'status': 200, 'length': 1}
        ),
        (
            {'query': 'Frank', 'page_size': 5, 'page_number': 0},
            {'status': 200, 'length': 1}  # Frank Darabont
        ),
        (
            {'query': 'Person', 'page_size': 5, 'page_number': 0},
            {'status': 200, 'length': 5}  # Первые 5 из сгенерированных
        ),
        (
            {'query': 'Person', 'page_size': 10, 'page_number': 1},
            {'status': 200, 'length': 10}  # Следующие 10
        ),
        (
            {'query': 'NonExistentPerson'},
            {'status': 404, 'detail': 'persons not found'}
        )
    ]
)
@pytest.mark.asyncio
async def test_person_search(es_write_person_data, query_data, expected_answer):
    # 1. Генерируем данные для ES
    bulk_query: list[dict] = []
    for row in test_persons_list:
        data = {'_index': 'persons', '_id': row['id']}
        data.update({'_source': row})
        bulk_query.append(data)

    # 2. Загружаем данные в ES
    await es_write_person_data(bulk_query, 'persons', MAPPING_PERSONS)

    # 3. Запрашиваем данные из ES по API
    async with aiohttp.ClientSession() as session:
        url = 'http://api:8000/api/v1/persons/search'
        async with session.get(url, params=query_data) as resp:
            body = await resp.json()
            status = resp.status

    # 4. Проверяем ответ
    assert status == expected_answer['status']

    if status == 200:
        assert len(body) == expected_answer['length']
        # Проверяем структуру первого элемента
        if body:
            assert 'id' in body[0]
            assert 'name' in body[0]  # API возвращает 'name', не 'full_name'
            assert 'films' in body[0]
    else:
        assert 'detail' in body
        assert body['detail'] == expected_answer['detail']
