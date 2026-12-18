from __future__ import annotations


class ApiError(Exception):
    """Базовая ошибка обращения к Open Food Facts (exit 1)."""

    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class ProductNotFound(ApiError):
    """HTTP 404 или `status: 0` в теле ответа (exit 1)."""


class RateLimitError(ApiError):
    """HTTP 429 после исчерпания retry (exit 1)."""


class InvalidInputError(Exception):
    """Неверный ввод пользователя — exit code 2."""
