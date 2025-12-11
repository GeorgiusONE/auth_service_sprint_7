"""
OpenTelemetry tracing configuration for Auth Service.

Настройка distributed tracing с использованием Jaeger для отслеживания
запросов через микросервисную архитектуру.
"""

import logging
from typing import Optional

from opentelemetry import trace
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.instrumentation.redis import RedisInstrumentor
from opentelemetry.sdk.resources import Resource, SERVICE_NAME, SERVICE_VERSION
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

logger = logging.getLogger(__name__)


def init_tracing(
    service_name: str,
    jaeger_host: str,
    jaeger_port: int,
    enabled: bool = True,
) -> Optional[trace.Tracer]:
    """
    Инициализация OpenTelemetry tracing с Jaeger exporter.

    Args:
        service_name: Имя сервиса для идентификации в Jaeger
        jaeger_host: Хост Jaeger agent
        jaeger_port: Порт Jaeger agent (обычно 6831)
        enabled: Включить/выключить tracing

    Returns:
        Tracer instance или None если tracing отключен
    """
    if not enabled:
        logger.info("Tracing is disabled")
        return None

    try:
        # Создание resource с метаданными сервиса
        resource = Resource(
            attributes={
                SERVICE_NAME: service_name,
                SERVICE_VERSION: "1.0.0",
                "environment": "development",
            }
        )

        # Настройка Jaeger exporter
        jaeger_exporter = JaegerExporter(
            agent_host_name=jaeger_host,
            agent_port=jaeger_port,
        )

        # Создание TracerProvider
        tracer_provider = TracerProvider(resource=resource)

        # Добавление BatchSpanProcessor для эффективной отправки spans
        span_processor = BatchSpanProcessor(jaeger_exporter)
        tracer_provider.add_span_processor(span_processor)

        # Установка глобального TracerProvider
        trace.set_tracer_provider(tracer_provider)

        logger.info(
            f"Tracing initialized successfully: service={service_name}, "
            f"jaeger={jaeger_host}:{jaeger_port}"
        )

        # Возврат tracer для использования в приложении
        return trace.get_tracer(__name__)

    except Exception as e:
        logger.error(f"Failed to initialize tracing: {e}", exc_info=True)
        logger.warning("Application will continue without tracing")
        return None


def instrument_app(app, engine=None, redis_client=None):
    """
    Инструментация FastAPI приложения и его зависимостей.

    Args:
        app: FastAPI application instance
        engine: SQLAlchemy engine для инструментации (опционально)
        redis_client: Redis client для инструментации (опционально)
    """
    try:
        # Инструментация FastAPI
        FastAPIInstrumentor.instrument_app(app)
        logger.info("FastAPI instrumented for tracing")

        # Инструментация SQLAlchemy
        if engine is not None:
            SQLAlchemyInstrumentor().instrument(engine=engine.sync_engine)
            logger.info("SQLAlchemy instrumented for tracing")

        # Инструментация Redis
        if redis_client is not None:
            RedisInstrumentor().instrument()
            logger.info("Redis instrumented for tracing")

    except Exception as e:
        logger.error(f"Failed to instrument application: {e}", exc_info=True)
        logger.warning("Application will continue with partial tracing")


def get_current_span() -> Optional[trace.Span]:
    """
    Получить текущий активный span.

    Returns:
        Текущий span или None
    """
    return trace.get_current_span()


def add_span_attribute(key: str, value: any):
    """
    Добавить атрибут к текущему span.

    Args:
        key: Ключ атрибута
        value: Значение атрибута
    """
    span = get_current_span()
    if span and span.is_recording():
        span.set_attribute(key, value)


def add_span_event(name: str, attributes: dict = None):
    """
    Добавить событие к текущему span.

    Args:
        name: Имя события
        attributes: Атрибуты события (опционально)
    """
    span = get_current_span()
    if span and span.is_recording():
        span.add_event(name, attributes=attributes or {})


def record_exception(exception: Exception):
    """
    Записать исключение в текущий span.

    Args:
        exception: Исключение для записи
    """
    span = get_current_span()
    if span and span.is_recording():
        span.record_exception(exception)
