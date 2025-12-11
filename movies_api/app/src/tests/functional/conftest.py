import asyncio

import pytest_asyncio
from elasticsearch import AsyncElasticsearch
from elasticsearch.helpers import async_bulk

from src.tests.functional.settings import settings


@pytest_asyncio.fixture(scope='session')
def event_loop():
    loop = asyncio.get_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(name='es_client', scope='session')
async def es_client():
    es_client = AsyncElasticsearch(hosts=f'http://{settings.elastic_host}:{settings.elastic_port}', verify_certs=False)
    yield es_client
    await es_client.close()


@pytest_asyncio.fixture(name='es_write_film_data')
def es_write_film_data(es_client):
    async def inner(data: list[dict], index_name: str, mapping: dict):
        if await es_client.indices.exists(index=index_name):
            await es_client.indices.delete(index=index_name)
        await es_client.indices.create(index=index_name, **mapping)

        updated, errors = await async_bulk(client=es_client, actions=data)

        if errors:
            raise Exception('Ошибка записи данных в Elasticsearch')
        
        # Ждем, пока данные проиндексируются
        await es_client.indices.refresh(index=index_name)
    return inner


@pytest_asyncio.fixture(name='es_write_person_data')
def es_write_person_data(es_client):
    async def inner(data: list[dict], index_name: str, mapping: dict):
        if await es_client.indices.exists(index=index_name):
            await es_client.indices.delete(index=index_name)
        await es_client.indices.create(index=index_name, **mapping)

        updated, errors = await async_bulk(client=es_client, actions=data)

        if errors:
            raise Exception('Ошибка записи данных в Elasticsearch')
        
        # Ждем, пока данные проиндексируются
        await es_client.indices.refresh(index=index_name)
    return inner


@pytest_asyncio.fixture(name='es_write_genre_data')
def es_write_genre_data(es_client):
    async def inner(data: list[dict], index_name: str, mapping: dict):
        if await es_client.indices.exists(index=index_name):
            await es_client.indices.delete(index=index_name)
        await es_client.indices.create(index=index_name, **mapping)

        updated, errors = await async_bulk(client=es_client, actions=data)

        if errors:
            raise Exception('Ошибка записи данных в Elasticsearch')
        
        # Ждем, пока данные проиндексируются
        await es_client.indices.refresh(index=index_name)
    return inner
