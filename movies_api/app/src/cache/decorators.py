from functools import wraps
from typing import Any, Callable, Optional
from src.cache.manager import CacheManager, CacheOptions
from src.core.logger import api_logger as logger


def cached(
    cache_manager: CacheManager = None,
    cache_manager_getter: Optional[Callable[[], CacheManager]] = None,
    endpoint: Optional[str] = None,
    params_extractor: Optional[Callable[..., dict[str, Any]]] = None,
    options: Optional[CacheOptions] = None
):
    """
    Декоратор для кеширования результатов функций
    
    :param cache_manager: менеджер кеша (если передан напрямую)
    :param cache_manager_getter: функция для получения менеджера кеша
    :param endpoint: имя endpoint (если None, используется имя функции)
    :param params_extractor: функция для извлечения параметров из аргументов
    :param options: настройки кеширования
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            cache_options = options or CacheOptions()
            
            # Получаем менеджер кеша
            if cache_manager is not None:
                manager = cache_manager
            elif cache_manager_getter is not None:
                manager = cache_manager_getter()
            else:
                raise ValueError("Необходимо передать cache_manager или cache_manager_getter")
            
            # Определяем endpoint
            actual_endpoint = endpoint or func.__name__
            
            # Извлекаем параметры
            if params_extractor:
                params = params_extractor(*args, **kwargs)
            else:
                # По умолчанию считаем, что все kwargs - это параметры
                params = kwargs or (args[0] if args else {})
            
            # Создаем функцию для выполнения оригинального запроса
            async def fetch_func(extracted_params: dict[str, Any]) -> Any:
                return await func(*args, **kwargs)
            
            # Используем менеджер кеша
            return await manager.get_cached_response(
                actual_endpoint, params, fetch_func, cache_options
            )
        
        return wrapper
    return decorator


class CacheServiceWrapper:
    """Wrapper для удобного использования cache service как декоратора"""
    
    def __init__(self, cache_manager: CacheManager):
        self.cache_manager = cache_manager
    
    def cached(
        self,
        endpoint: Optional[str] = None,
        params_extractor: Optional[Callable[..., dict[str, Any]]] = None,
        options: Optional[CacheOptions] = None
    ):
        """
        Метод для создания декоратора кеширования
        """
        return cached(
            cache_manager=self.cache_manager,
            endpoint=endpoint,
            params_extractor=params_extractor,
            options=options
        )
