from __future__ import annotations

import time
from types import TracebackType
from typing import Any

import httpx
from pydantic import ValidationError

from nutricli.api.exceptions import ApiError, ProductNotFound, RateLimitError
from nutricli.config import Settings
from nutricli.models import Product, SearchResponse
from nutricli.utils.logging import get_logger

logger = get_logger("api")

PRODUCT_FIELDS = (
    "code,product_name,brands,quantity,serving_size,nutrition_grades,"
    "nutriscore_score,nova_group,ecoscore_grade,ingredients_text,"
    "allergens_tags,traces_tags,additives_tags,labels_tags,"
    "categories_tags,countries_tags,stores_tags,image_url,"
    "nutriments,nutriscore_data"
)

SEARCH_FIELDS = (
    "code,product_name,brands,nutrition_grades,nutriscore_score,"
    "nova_group,nutriments"
)


class ApiClient:
    """httpx-клиент Open Food Facts: timeout, retry на 429/5xx, User-Agent."""

    def __init__(
        self,
        settings: Settings,
        *,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._settings = settings
        self._client = httpx.Client(
            base_url=settings.base_url,
            headers={
                "User-Agent": settings.user_agent,
                "Accept": "application/json",
            },
            timeout=httpx.Timeout(settings.timeout),
            follow_redirects=True,
            transport=transport,
        )

    def __enter__(self) -> ApiClient:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()

    def close(self) -> None:
        self._client.close()

    # --- public API ------------------------------------------------------

    def get_product(self, barcode: str) -> Product:
        """GET /api/v2/product/{barcode}."""
        response = self._request(
            "GET",
            f"/api/v2/product/{barcode}",
            params={"fields": PRODUCT_FIELDS},
        )
        payload = self._json(response)

        if payload.get("status") == 0:
            raise ProductNotFound(f"Product {barcode!r} not found in Open Food Facts.")

        product_data = payload.get("product")
        if not isinstance(product_data, dict):
            raise ApiError("Unexpected product response: missing 'product' object.")

        product_data.setdefault("code", barcode)

        try:
            return Product.model_validate(product_data)
        except ValidationError as exc:
            raise ApiError(f"Invalid product payload for {barcode}: {exc}") from exc

    def search(
        self,
        *,
        grade: str | None = None,
        category: str | None = None,
        brand: str | None = None,
        country: str | None = None,
        label: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> SearchResponse:
        """GET /api/v2/search — структурированный поиск (без full-text)."""
        params: dict[str, Any] = {
            "page": page,
            "page_size": page_size,
            "fields": SEARCH_FIELDS,
        }

        if grade:
            normalized = grade.strip().upper()
            if normalized not in {"A", "B", "C", "D", "E"}:
                raise ApiError(f"Invalid Nutri-Score grade {grade!r}; expected A–E.")
            params["nutrition_grades_tags"] = normalized.lower()
        if category:
            params["categories_tags_en"] = self._tag(category)
        if brand:
            params["brands_tags"] = self._tag(brand)
        if country:
            params["countries_tags_en"] = self._tag(country)
        if label:
            params["labels_tags"] = self._tag(label)

        if len(params) == 3:
            raise ApiError("At least one search filter is required.")

        response = self._request("GET", "/api/v2/search", params=params)
        return self._parse_search(self._json(response))

    def search_legacy(
        self,
        query: str,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> SearchResponse:
        """GET /cgi/search.pl — полнотекстовый поиск (v2 его не поддерживает)."""
        query = query.strip()
        if not query:
            raise ApiError("Search query must not be empty.")

        response = self._request(
            "GET",
            "/cgi/search.pl",
            params={
                "search_terms": query,
                "search_simple": 1,
                "action": "process",
                "json": 1,
                "page": page,
                "page_size": page_size,
                "fields": SEARCH_FIELDS,
            },
        )
        return self._parse_search(self._json(response))

    # --- internals -------------------------------------------------------

    @staticmethod
    def _tag(value: str) -> str:
        value = value.strip()
        if ":" in value:
            return value
        return value.lower().replace(" ", "-")

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
    ) -> httpx.Response:
        attempts = self._settings.max_retries + 1

        for attempt in range(attempts):
            try:
                response = self._client.request(method, path, params=params)
            except httpx.TimeoutException as exc:
                if attempt == attempts - 1:
                    raise ApiError(
                        f"Request timed out after {self._settings.timeout}s."
                    ) from exc
                self._sleep_backoff(attempt)
                continue
            except httpx.HTTPError as exc:
                if attempt == attempts - 1:
                    raise ApiError(f"Network error: {exc}") from exc
                self._sleep_backoff(attempt)
                continue

            logger.debug("%s %s -> %s", method, path, response.status_code)

            if response.status_code == 404:
                raise ProductNotFound(
                    f"Resource not found: {path}", status_code=404
                )

            if response.status_code == 429:
                if attempt == attempts - 1:
                    raise RateLimitError(
                        "Open Food Facts rate limit reached (HTTP 429).",
                        status_code=429,
                    )
                wait = self._retry_after(response, attempt)
                logger.warning("HTTP 429; retrying after %.1fs", wait)
                time.sleep(wait)
                continue

            if 500 <= response.status_code < 600:
                if attempt == attempts - 1:
                    raise ApiError(
                        f"Server error (HTTP {response.status_code}).",
                        status_code=response.status_code,
                    )
                self._sleep_backoff(attempt)
                continue

            if response.status_code >= 400:
                snippet = response.text[:200].replace("\n", " ")
                raise ApiError(
                    f"API error (HTTP {response.status_code}): {snippet}",
                    status_code=response.status_code,
                )

            return response

        raise ApiError("Request failed after retries.")

    @staticmethod
    def _retry_after(response: httpx.Response, attempt: int) -> float:
        header = response.headers.get("Retry-After")
        if header:
            try:
                return max(0.0, min(float(header), 60.0))
            except ValueError:
                pass
        return min(2.0**attempt, 30.0)

    @staticmethod
    def _sleep_backoff(attempt: int) -> None:
        time.sleep(min(2.0**attempt, 30.0))

    @staticmethod
    def _json(response: httpx.Response) -> dict[str, Any]:
        try:
            payload = response.json()
        except ValueError as exc:
            raise ApiError("Invalid JSON in Open Food Facts response.") from exc
        if not isinstance(payload, dict):
            raise ApiError("Unexpected JSON payload from Open Food Facts.")
        return payload

    @staticmethod
    def _parse_search(payload: dict[str, Any]) -> SearchResponse:
        try:
            return SearchResponse.model_validate(payload)
        except ValidationError as exc:
            raise ApiError(f"Invalid search response: {exc}") from exc