"""HTTP-клиент Open Food Facts: лимитеры, ретраи, разбор конвертов."""
from __future__ import annotations

import asyncio
import time
from typing import Any

import httpx
from pydantic import ValidationError

from nutricli.config import Settings, get_settings
from nutricli.models import Product, SearchResponse

PRODUCT_FIELDS = (
    "code,product_name,brands,categories,quantity,nutriscore_grade,"
    "nutriscore_score,nova_group,nutriments,ingredients_text,"
    "image_front_small_url,allergens,allergens_tags,additives_tags"
)
SEARCH_FIELDS = "code,product_name,brands,nutriscore_grade"

CODE_LENGTHS = (8, 12, 13, 14)

PRODUCT_PATH = "/api/v2/product/{code}.json"
SEARCH_PATH = "/api/v2/search"
SEARCH_LEGACY_PATH = "/cgi/search.pl"


class ApiError(Exception):
    """Общая ошибка обмена с API."""


class ProductNotFound(ApiError):
    """Продукт отсутствует в базе OFF."""


class RateLimitError(ApiError):
    """Превышен лимит запросов."""


def normalize_category_tag(tag: str) -> str:
    """«breakfast_cereals» → «en:breakfast-cereals»; явный префикс не трогаем."""
    tag = tag.strip().replace("_", "-")
    if ":" in tag:
        return tag
    return f"en:{tag}"


class _Limiter:
    """Минимальный интервал между последовательными запросами."""

    def __init__(self, interval: float) -> None:
        self._interval = interval
        self._last = 0.0

    async def wait(self) -> None:
        if self._interval <= 0:
            return
        now = time.monotonic()
        delay = self._last + self._interval - now
        if delay > 0:
            await asyncio.sleep(delay)
        self._last = time.monotonic()


class ApiClient:


    def __init__(self, settings: Settings | None = None) -> None:
        self._s = settings or get_settings()
        self._http = httpx.AsyncClient(
            base_url=str(self._s.base_url),
            timeout=self._s.timeout,
            headers={"User-Agent": self._s.user_agent},
            follow_redirects=True,
        )

        self._retries = self._s.max_retries
        self._product_limiter = _Limiter(self._s.product_interval)
        self._search_limiter = _Limiter(self._s.search_interval)

    async def aclose(self) -> None:
        await self._http.aclose()

    async def __aenter__(self) -> "ApiClient":
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.aclose()

    async def _request(
        self, path: str, params: dict[str, Any], *, limiter: _Limiter
    ) -> Any:
        attempt = 0
        while True:
            await limiter.wait()
            try:
                resp = await self._http.get(path, params=params)
            except httpx.RequestError as exc:  # только сетевые ошибки
                if attempt >= self._retries:
                    raise ApiError(
                        f"Сетевая ошибка: {exc.__class__.__name__}: {exc}"
                    ) from exc
                attempt += 1
                await asyncio.sleep(1.5 ** (attempt - 1))
                continue

            if resp.status_code == 429:
                if attempt >= self._retries:
                    raise RateLimitError(
                        "Превышен лимит запросов (429). Попробуйте позже."
                    )
                attempt += 1
                try:
                    pause = min(float(resp.headers.get("Retry-After", "1")), 5.0)
                except ValueError:
                    pause = 1.0
                await asyncio.sleep(max(pause, 0.0))
                continue

            if resp.status_code >= 500:
                if attempt >= self._retries:
                    raise ApiError(f"Ошибка сервера: HTTP {resp.status_code}")
                attempt += 1
                await asyncio.sleep(1.5 ** (attempt - 1))
                continue

            if resp.status_code == 404:
                raise ProductNotFound(f"Ресурс не найден (HTTP 404): {path}")

            if resp.status_code != 200:
                raise ApiError(f"Неожиданный ответ API: HTTP {resp.status_code}")

            try:
                return resp.json()
            except ValueError as exc:
                raise ApiError(
                    f"Ответ API не является корректным JSON: {exc}"
                ) from exc

    async def get_product(self, code: str) -> Product:
        code = code.strip()
        if not code.isdigit() or len(code) not in CODE_LENGTHS:
            raise ApiError(f"«{code}» не похож на штрих-код EAN (8/12/13/14 цифр).")
        data = await self._request(
            PRODUCT_PATH.format(code=code),
            {"fields": PRODUCT_FIELDS},
            limiter=self._product_limiter,
        )
        status = data.get("status") if isinstance(data, dict) else None
        if status is not None:
            # Полный конверт OFF: {"status": 1, "product": {...}}
            product = data.get("product") or {}
            found = status in (1, "1")
        elif isinstance(data, dict) and data:
            # Голый объект продукта (так отдают некоторые обёртки и моки)
            product = data
            found = True
        else:
            product, found = {}, False
        # OFF отвечает 200 + {"status": 0} на несуществующий код — считаем это «не найдено».
        if not found or not product:
            raise ProductNotFound(
                f"Продукт с кодом {code} не найден в базе Open Food Facts."
            )
        try:
            return Product.model_validate(product)
        except ValidationError as exc:
            raise ApiError(
                f"Неожиданная схема ответа для продукта: "
                f"{exc.error_count()} ошибок валидации."
            ) from exc

    def _search_params(
        self,
        term: str | None,
        categories: list[str] | None,
        grades: list[str] | None,
        page: int,
        page_size: int,
        sort_by: str | None,
    ) -> dict[str, Any]:
        if not 1 <= page_size <= 100:
            raise ApiError("page_size должен быть от 1 до 100.")
        params: dict[str, Any] = {
            "fields": SEARCH_FIELDS,
            "page": page,
            "page_size": page_size,
        }
        if term:
            params["search_terms"] = term
        if categories:
            params["categories_tags"] = ",".join(
                normalize_category_tag(c) for c in categories
            )
        if grades:
            params["nutrition_grades_tags"] = ",".join(
                g.strip().lower() for g in grades
            )
        if sort_by:
            params["sort_by"] = sort_by
        return params

    async def search(
        self,
        *,
        term: str | None = None,
        categories: list[str] | None = None,
        nutriscore_grades: list[str] | None = None,
        page: int = 1,
        page_size: int = 20,
        sort_by: str | None = None,
    ) -> SearchResponse:
        params = self._search_params(
            term, categories, nutriscore_grades, page, page_size, sort_by
        )
        data = await self._request(SEARCH_PATH, params, limiter=self._search_limiter)
        return self._parse_search(data)

    async def search_legacy(
        self,
        *,
        term: str | None = None,
        categories: list[str] | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> SearchResponse:
        params = self._search_params(term, categories, None, page, page_size, None)
        params["json"] = "1"
        data = await self._request(
            SEARCH_LEGACY_PATH, params, limiter=self._search_limiter
        )
        return self._parse_search(data)

    @staticmethod
    def _parse_search(data: Any) -> SearchResponse:
        if not isinstance(data, dict):
            raise ApiError("Неожиданный формат ответа поиска.")
        try:
            return SearchResponse.model_validate(data)
        except ValidationError as exc:
            raise ApiError(
                f"Неожиданная схема ответа поиска: "
                f"{exc.error_count()} ошибок валидации."
            ) from exc
