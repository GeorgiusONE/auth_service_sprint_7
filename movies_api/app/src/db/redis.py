from redis.asyncio import Redis
from src.cache import CacheFactory, CacheManager

redis: Redis | None = None


# Функция понадобится при внедрении зависимостей
async def get_redis() -> Redis:
    return redis


# Функция для получения менеджера кеша
async def get_cache_manager() -> CacheManager:
    redis_client = await get_redis()
    return CacheFactory.create_cache_manager(redis_client)
