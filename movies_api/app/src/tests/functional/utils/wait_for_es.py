import time

from elasticsearch import Elasticsearch

from src.tests.functional.settings import settings

if __name__ == '__main__':
    es_client = Elasticsearch(hosts=f'http://{settings.elastic_host}:{settings.elastic_port}')
    while True:
        if es_client.ping():
            break
        time.sleep(1)