from contextlib import asynccontextmanager

from elasticsearch import AsyncElasticsearch
from fastapi import FastAPI
from fastapi.responses import ORJSONResponse
from redis.asyncio import Redis

from src.api.v1 import films, genres, persons
from src.core.config import settings, init_cache_service
from src.core.tracing import init_tracing, instrument_app
from src.db import elastic, redis
from src.middleware import AuthMiddleware, RequestIDMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    redis.redis = Redis(host=settings.redis_host, port=settings.redis_port)
    elastic.es = AsyncElasticsearch(hosts=[f"http://{settings.elastic_host}"
                                           f":{settings.elastic_port}"])
    # Инициализируем cache service
    init_cache_service(redis.redis)
    
    # Инициализация Distributed Tracing
    init_tracing(
        service_name=settings.service_name,
        jaeger_host=settings.jaeger_host,
        jaeger_port=settings.jaeger_port,
        enabled=settings.jaeger_enabled,
    )
    
    yield
    await redis.redis.close()
    await elastic.es.close()


app = FastAPI(
    title=settings.project_name,
    docs_url='/api/openapi',
    openapi_url='/api/openapi.json',
    default_response_class=ORJSONResponse,
    lifespan=lifespan
)

# Add Request ID middleware
app.add_middleware(RequestIDMiddleware)

# Add authentication middleware
app.add_middleware(AuthMiddleware)

# Инструментация приложения для tracing
instrument_app(app, redis_client=redis.redis)

# Подключаем роутеры к серверу
# Теги указываем для удобства навигации по документации
app.include_router(films.router,
                   prefix='/api/v1/films',
                   tags=['films'])

app.include_router(genres.router,
                   prefix='/api/v1/genres',
                   tags=['genres'])

app.include_router(persons.router,
                   prefix='/api/v1/persons',
                   tags=['persons'])
