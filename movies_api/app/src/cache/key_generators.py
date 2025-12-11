import hashlib
import json
from typing import Any
from src.cache.interfaces import KeyGenerator


class MD5KeyGenerator(KeyGenerator):
    """Генератор ключей на основе MD5 хеша"""
    
    def generate_key(self, namespace: str, endpoint: str, params: dict[str, Any]) -> str:
        """Генерировать ключ кеша на основе MD5 хеша параметров"""
        param_str = json.dumps(params, sort_keys=True)
        param_hash = hashlib.md5(param_str.encode()).hexdigest()
        return f"{namespace}:{endpoint}:{param_hash}"


class SimpleKeyGenerator(KeyGenerator):
    """Простой генератор ключей без хеширования (для отладки)"""
    
    def generate_key(self, namespace: str, endpoint: str, params: dict[str, Any]) -> str:
        """Генерировать простой ключ кеша"""
        param_str = "_".join(f"{k}={v}" for k, v in sorted(params.items()))
        return f"{namespace}:{endpoint}:{param_str}"
