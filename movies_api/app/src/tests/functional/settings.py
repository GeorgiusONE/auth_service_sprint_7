import os

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

from src.core.config import Settings


class TestSettings(Settings):
    # Переопределяем env_file для тестов, если используем отдельный файл
    model_config = SettingsConfigDict(env_file='.env.test', env_file_encoding='utf-8')


# Корень проекта
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

settings = TestSettings()