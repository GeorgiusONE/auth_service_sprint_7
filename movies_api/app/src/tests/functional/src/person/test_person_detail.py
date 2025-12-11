import uuid
import aiohttp
import pytest

from src.tests.functional.testdata.es_person import MAPPING_PERSONS, test_persons_list


@pytest.mark.parametrize(
    'query_data, expected_answer',
    [
        (
            {'person_id': 'eaa54347-65f8-4ecf-b834-87bb4c15f949'},
            {'status': 200, 'person_uuid': 'eaa54347-65f8-4ecf-b834-87bb4c15f949'}
        ),
        (
            {'person_id': str(uuid.uuid4())},
            {'status': 404, 'detail': 'person not found'}
        )
    ]
)
@pytest.mark.asyncio
async def test_person_detail(es_write_person_data, query_data, expected_answer):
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
        url = f'http://api:8000/api/v1/persons/{query_data["person_id"]}'
        async with session.get(url) as resp:
            body = await resp.json()
            status = resp.status

    # 4. Проверяем ответ
    assert status == expected_answer['status']

    if status == 200:
        assert body['id'] == expected_answer['person_uuid']
        assert 'name' in body  # API возвращает 'name', не 'full_name'
        assert 'films' in body
        assert isinstance(body['films'], list)
    else:
        assert 'detail' in body
        assert body['detail'] == expected_answer['detail']
