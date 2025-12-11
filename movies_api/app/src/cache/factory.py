from redis.asyncio import Redis
from src.cache.manager import CacheManager
from src.cache.repositories import RedisCacheRepository
from src.cache.key_generators import MD5KeyGenerator
from src.cache.serializers import JSONSerializer


class CacheFactory:
    """Фабрика для создания компонентов кеширования"""
    
    @staticmethod
    def create_cache_manager(
        redis_client: Redis,
        namespace: str = "api_cache"
    ) -> CacheManager:
        """
        Создать менеджер кеша с компонентами по умолчанию
        
        :param redis_client: клиент Redis
        :param namespace: пространство имен для кеша
        :return: настроенный менеджер кеша
        """
        repository = RedisCacheRepository(redis_client)
        key_generator = MD5KeyGenerator()
        serializer = JSONSerializer()
        
        return CacheManager(
            repository=repository,
            key_generator=key_generator,
            serializer=serializer,
            namespace=namespace
        )
