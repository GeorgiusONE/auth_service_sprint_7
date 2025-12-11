import json
from datetime import datetime, date
from typing import Any
from uuid import UUID
from pydantic import BaseModel
from src.cache.interfaces import Serializer


class JSONSerializer(Serializer):
    """JSON сериализатор с поддержкой кастомных типов"""
    
    def serialize(self, data: Any) -> str:
        """Сериализовать данные в JSON строку"""
        return json.dumps(data, default=self._custom_serializer)
    
    def deserialize(self, data: str) -> Any:
        """Десериализовать JSON строку в данные"""
        return json.loads(data)
    
    def _custom_serializer(self, obj):
        """Кастомный сериализатор для специальных типов"""
        if isinstance(obj, (datetime, date)):
            return obj.isoformat()
        if isinstance(obj, UUID):
            return str(obj)
        if isinstance(obj, BaseModel):
            return obj.model_dump()
        raise TypeError(f"Object of type {type(obj)} is not JSON serializable")
