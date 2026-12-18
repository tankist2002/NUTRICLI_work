"""Конфигурация nutricli: env-переменные NUTRICLI_* с разумными значениями по умолчанию."""
from __future__ import annotations

from functools import lru_cache

from pydantic import Field, HttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="NUTRICLI_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    base_url: HttpUrl = Field(
        default=HttpUrl("https://world.openfoodfacts.org"),
        description="Базовый URL API Open Food Facts.",
    )
    user_agent_name: str = Field(
        default="nutricli",
        description="Имя в User-Agent.",
    )
    contact_email: str = Field(
        default="mikemaus2002@gmail.com",
        description="Контакт для User-Agent — вежливое требование OFF.",
    )
    timeout: float = Field(
        default=10.0,
        description="Таймаут HTTP-запроса, с.",
    )
    product_interval: float = Field(
        default=1.0,
        description="Минимальная пауза между запросами продукта, с.",
    )
    search_interval: float = Field(
        default=3.0,
        description="Минимальная пауза между поисковыми запросами, с.",
    )
    max_retries: int = Field(
        default=3,
        ge=0,
        description="Число повторов при 429/5xx и сетевых ошибках.",
    )
    verbose: bool = Field(
        default=False,
        description="Подробные логи в stderr.",
    )

    @property
    def user_agent(self) -> str:
        return f"{self.user_agent_name}/0.1.0 ({self.contact_email})"


@lru_cache
def get_settings() -> Settings:
    return Settings()
