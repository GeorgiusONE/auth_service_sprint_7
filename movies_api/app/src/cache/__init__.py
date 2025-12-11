"""
Модуль кеширования, реализованный согласно принципам SOLID

Основные компоненты:
- interfaces: абстракции для всех компонентов кеширования
- repositories: конкретные реализации хранилищ кеша
- key_generators: генераторы ключей кеша
- serializers: сериализаторы данных
- manager: основной менеджер кеша
- decorators: декораторы для кеширования
- factory: фабрика для создания компонентов
"""

from .interfaces import CacheRepository, KeyGenerator, Serializer
from .repositories import RedisCacheRepository
from .key_generators import MD5KeyGenerator, SimpleKeyGenerator
from .serializers import JSONSerializer
from .manager import CacheManager, CacheOptions
from .decorators import cached
from .factory import CacheFactory

__all__ = [
    # Интерфейсы
    'CacheRepository',
    'KeyGenerator', 
    'Serializer',
    
    # Реализации
    'RedisCacheRepository',
    'MD5KeyGenerator',
    'SimpleKeyGenerator',
    'JSONSerializer',
    
    # Основные классы
    'CacheManager',
    'CacheOptions',
    
    # Утилиты
    'cached',
    'CacheFactory',
]
