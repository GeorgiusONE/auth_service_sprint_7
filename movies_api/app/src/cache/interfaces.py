from abc import ABC, abstractmethod
from typing import Any, Optional


class CacheRepository(ABC):
    """Абстрактный интерфейс для работы с кешем"""
    
    @abstractmethod
    async def get(self, key: str) -> Optional[str]:
        """Получить значение по ключу"""
        pass
    
    @abstractmethod
    async def set(self, key: str, value: str, ttl: int) -> None:
        """Установить значение с TTL"""
        pass
    
    @abstractmethod
    async def delete(self, key: str) -> None:
        """Удалить значение по ключу"""
        pass
    
    @abstractmethod
    async def delete_pattern(self, pattern: str) -> None:
        """Удалить все ключи по паттерну"""
        pass


class KeyGenerator(ABC):
    """Абстрактный интерфейс для генерации ключей кеша"""
    
    @abstractmethod
    def generate_key(self, namespace: str, endpoint: str, params: dict[str, Any]) -> str:
        """Генерировать ключ кеша"""
        pass


class Serializer(ABC):
    """Абстрактный интерфейс для сериализации данных"""
    
    @abstractmethod
    def serialize(self, data: Any) -> str:
        """Сериализовать данные в строку"""
        pass
    
    @abstractmethod
    def deserialize(self, data: str) -> Any:
        """Десериализовать строку в данные"""
        pass
