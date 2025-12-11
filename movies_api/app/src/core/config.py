import os
from logging import config as logging_config

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

from src.core.logger import LOGGING

# Применяем настройки логирования
logging_config.dictConfig(LOGGING)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8')
    project_name: str = 'Some project name'
    redis_host: str = 'redis'
    redis_port: int = 6379
    elastic_host: str = Field('elastic_search', alias='ELASTIC_HOST_NAME')
    elastic_port: int = Field(9200, alias='ELASTIC_PORT')
    
    # Auth service integration
    auth_service_url: str = Field(
        'http://auth-service:8000',
        alias='AUTH_SERVICE_URL'
    )
    auth_cache_ttl: int = Field(300, alias='AUTH_CACHE_TTL')  # 5 minutes
    graceful_degradation_enabled: bool = Field(
        True,
        alias='GRACEFUL_DEGRADATION_ENABLED'
    )
    
    # Jaeger Tracing
    jaeger_enabled: bool = Field(True, alias='JAEGER_ENABLED')
    jaeger_host: str = Field('jaeger', alias='JAEGER_HOST')
    jaeger_port: int = Field(6831, alias='JAEGER_PORT')
    service_name: str = Field('movies-api', alias='SERVICE_NAME')


# Корень проекта
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

settings = Settings()

# Глобальная переменная для cache service
cache_service = None


def init_cache_service(redis_client):
    """Инициализация cache service"""
    global cache_service
    from src.cache.factory import CacheFactory
    cache_service = CacheFactory.create_cache_manager(redis_client)
    return cache_service


def get_cache_service():
    """Получить cache service"""
    if cache_service is None:
        raise RuntimeError("Cache service не инициализирован")
    return cache_service
