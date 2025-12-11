"""
Middleware для обработки x-request-id.

Обеспечивает сквозную трассировку запросов через микросервисную архитектуру
путем добавления уникального идентификатора к каждому запросу.
"""

import logging
import uuid
from typing import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from src.core.tracing import add_span_attribute

logger = logging.getLogger(__name__)

# Имя заголовка для request ID
REQUEST_ID_HEADER = "x-request-id"


class RequestIDMiddleware(BaseHTTPMiddleware):
    """
    Middleware для обработки x-request-id.

    Функционал:
    - Извлекает x-request-id из входящих запросов
    - Генерирует новый UUID если отсутствует
    - Добавляет в response headers
    - Добавляет в логи (через contextvars)
    - Добавляет в Jaeger spans как tag
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Обработка запроса с добавлением request ID.

        Args:
            request: Входящий HTTP запрос
            call_next: Следующий обработчик в цепочке

        Returns:
            Response с добавленным x-request-id header
        """
        # Извлечение или генерация request ID
        request_id = request.headers.get(REQUEST_ID_HEADER)

        if not request_id:
            # Генерация нового UUID если отсутствует
            request_id = str(uuid.uuid4())
            logger.debug(f"Generated new request ID: {request_id}")
        else:
            logger.debug(f"Using existing request ID: {request_id}")

        # Сохранение request ID в request state для доступа в handlers
        request.state.request_id = request_id

        # Добавление request ID в текущий span (если tracing включен)
        try:
            add_span_attribute("request.id", request_id)
            add_span_attribute("http.method", request.method)
            add_span_attribute("http.url", str(request.url))
            add_span_attribute("http.client_ip", request.client.host if request.client else "unknown")
        except Exception as e:
            logger.debug(f"Failed to add span attributes: {e}")

        # Добавление request ID в контекст логирования
        # Это позволит включать request_id во все логи в рамках этого запроса
        extra = {"request_id": request_id}

        # Логирование входящего запроса
        logger.info(
            f"Incoming request: {request.method} {request.url.path}",
            extra=extra,
        )

        # Обработка запроса
        try:
            response = await call_next(request)

            # Добавление request ID в response headers
            response.headers[REQUEST_ID_HEADER] = request_id

            # Логирование ответа
            logger.info(
                f"Response: {request.method} {request.url.path} - Status: {response.status_code}",
                extra=extra,
            )

            # Добавление статуса ответа в span
            try:
                add_span_attribute("http.status_code", response.status_code)
            except Exception as e:
                logger.debug(f"Failed to add response status to span: {e}")

            return response

        except Exception as e:
            # Логирование ошибки с request ID
            logger.error(
                f"Error processing request: {request.method} {request.url.path} - {str(e)}",
                extra=extra,
                exc_info=True,
            )

            # Добавление информации об ошибке в span
            try:
                add_span_attribute("error", True)
                add_span_attribute("error.message", str(e))
            except Exception:
                pass

            # Пробрасываем исключение дальше
            raise


def get_request_id(request: Request) -> str:
    """
    Получить request ID из request state.

    Args:
        request: FastAPI Request object

    Returns:
        Request ID или "unknown" если не найден
    """
    return getattr(request.state, "request_id", "unknown")
