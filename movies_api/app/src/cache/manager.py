from dataclasses import dataclass
from typing import Any, Callable, Optional
from src.cache.interfaces import CacheRepository, KeyGenerator, Serializer
from src.core.logger import api_logger as logger


@dataclass
class CacheOptions:
    """Настройки кеширования"""
    ttl: int = 300  # Время жизни кеша в секундах


class CacheManager:
    """Менеджер кеша, координирующий работу всех компонентов"""
    
    def __init__(
        self,
        repository: CacheRepository,
        key_generator: KeyGenerator,
        serializer: Serializer,
        namespace: str = "api_cache"
    ):
        self.repository = repository
        self.key_generator = key_generator
        self.serializer = serializer
        self.namespace = namespace
    
    async def get_cached_response(
        self,
        endpoint: str,
        params: dict[str, Any],
        fetch_func: Callable[[dict[str, Any]], Any],
        options: Optional[CacheOptions] = None
    ) -> Any:
        """
        Получить кешированный ответ или выполнить и закешировать запрос
        
        :param endpoint: имя endpoint API
        :param params: параметры запроса
        :param fetch_func: функция для выполнения запроса
        :param options: настройки кеширования
        :return: результат запроса
        """
        options = options or CacheOptions()
        cache_key = self.key_generator.generate_key(self.namespace, endpoint, params)
        
        try:
            # Попытка получить из кеша
            cached_data = await self.repository.get(cache_key)
            if cached_data is not None:
                logger.debug(f"Cache hit for endpoint: {endpoint}")
                return self.serializer.deserialize(cached_data)
            
            # Кеш промах - выполняем запрос
            logger.debug(f"Cache miss for endpoint: {endpoint}. Fetching data...")
            result = await fetch_func(params)
            
            # Сохраняем в кеш
            serialized_result = self.serializer.serialize(result)
            await self.repository.set(cache_key, serialized_result, options.ttl)
            
            return result
            
        except Exception as e:
            logger.error(f"Error during cache operation for {endpoint}: {str(e)}")
            raise
    
    async def invalidate_cache(self, endpoint: str, params: dict[str, Any]) -> None:
        """
        Инвалидировать кеш для конкретного endpoint и параметров
        
        :param endpoint: имя endpoint API
        :param params: параметры запроса
        """
        cache_key = self.key_generator.generate_key(self.namespace, endpoint, params)
        await self.repository.delete(cache_key)
        logger.debug(f"Cache invalidated for endpoint: {endpoint}")
    
    async def clear_namespace(self, namespace: Optional[str] = None) -> None:
        """
        Очистить весь кеш для указанного пространства имен
        
        :param namespace: пространство имен (если None, используется основное)
        """
        target_namespace = namespace or self.namespace
        pattern = f"{target_namespace}:*"
        await self.repository.delete_pattern(pattern)
        logger.info(f"Cleared cache namespace: {target_namespace}")
