from __future__ import annotations

import re
from functools import lru_cache
from typing import Self

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from nutricli import __version__

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class Settings(BaseSettings):
    """Effective runtime configuration (env vars > .env > defaults)."""

    model_config = SettingsConfigDict(
        env_prefix="NUTRICLI_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "nutricli"
    contact_email: str = "nutricli@example.org"
    base_url: str = "https://world.openfoodfacts.org"
    timeout: float = Field(default=10.0, gt=0, le=120)
    verbose: bool = False
    max_retries: int = Field(default=3, ge=0, le=10)
    user_agent: str = ""

    @field_validator("base_url")
    @classmethod
    def _validate_base_url(cls, value: str) -> str:
        value = value.strip().rstrip("/")
        if not value.startswith(("http://", "https://")):
            raise ValueError("NUTRICLI_BASE_URL must start with http:// or https://")
        return value

    @field_validator("contact_email")
    @classmethod
    def _validate_email(cls, value: str) -> str:
        value = value.strip()
        if not _EMAIL_RE.fullmatch(value):
            raise ValueError("NUTRICLI_CONTACT_EMAIL must be a valid e-mail address")
        return value

    @model_validator(mode="after")
    def _default_user_agent(self) -> Self:
        if not self.user_agent:
            self.user_agent = f"{self.app_name}/{__version__} ({self.contact_email})"
        return self

    @property
    def contact_email_is_placeholder(self) -> bool:
        return self.contact_email.lower().endswith("@example.org")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
