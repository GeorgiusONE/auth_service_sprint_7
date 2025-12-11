from typing import Optional
from redis.asyncio import Redis
from src.cache.interfaces import CacheRepository
from src.core.logger import api_logger as logger


class RedisCacheRepository(CacheRepository):
    """Конкретная реализация кеша на основе Redis"""
    
    def __init__(self, redis_client: Redis):
        self.redis = redis_client
    
    async def get(self, key: str) -> Optional[str]:
        """Получить значение по ключу из Redis"""
        try:
            result = await self.redis.get(key)
            if result:
                logger.debug(f"Cache hit for key: {key}")
                return result.decode('utf-8') if isinstance(result, bytes) else result
            logger.debug(f"Cache miss for key: {key}")
            return None
        except Exception as e:
            logger.error(f"Error getting cache key {key}: {str(e)}")
            return None
    
    async def set(self, key: str, value: str, ttl: int) -> None:
        """Установить значение с TTL в Redis"""
        try:
            await self.redis.setex(key, ttl, value)
            logger.debug(f"Cache set for key: {key} with TTL: {ttl}")
        except Exception as e:
            logger.error(f"Error setting cache key {key}: {str(e)}")
            raise
    
    async def delete(self, key: str) -> None:
        """Удалить значение по ключу из Redis"""
        try:
            await self.redis.delete(key)
            logger.debug(f"Cache deleted for key: {key}")
        except Exception as e:
            logger.error(f"Error deleting cache key {key}: {str(e)}")
            raise
    
    async def delete_pattern(self, pattern: str) -> None:
        """Удалить все ключи по паттерну из Redis"""
        try:
            async for key in self.redis.scan_iter(match=pattern):
                await self.redis.delete(key)
            logger.info(f"Cache cleared for pattern: {pattern}")
        except Exception as e:
            logger.error(f"Error clearing cache pattern {pattern}: {str(e)}")
            raise
