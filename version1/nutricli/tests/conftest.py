from __future__ import annotations

import httpx
import pytest

from nutricli.config import Settings, get_settings

PRODUCT_URL = "https://world.openfoodfacts.org/api/v2/product/3017620422003"
PRODUCT_URL_2 = "https://world.openfoodfacts.org/api/v2/product/8076809513692"
SEARCH_URL = "https://world.openfoodfacts.org/api/v2/search"
LEGACY_URL = "https://world.openfoodfacts.org/cgi/search.pl"

PRODUCT_PAYLOAD: dict = {
    "status": 1,
    "product": {
        "code": "3017620422003",
        "product_name": "Nutella",
        "brands": "Ferrero",
        "nutrition_grades": "e",
        "nova_group": 4,
        "nutriments": {
            "energy-kcal_100g": 539,
            "proteins_100g": 6.3,
            "fat_100g": 30.9,
            "carbohydrates_100g": 57.5,
            "sugars_100g": 56.3,
            "salt_100g": 0.107,
        },
    },
}

SEARCH_PAYLOAD: dict = {
    "count": 1,
    "page": 1,
    "page_size": 20,
    "products": [
        {
            "code": "3017620422003",
            "product_name": "Nutella",
            "brands": "Ferrero",
            "nutrition_grades": "e",
            "nova_group": 4,
        }
    ],
}


@pytest.fixture(autouse=True)
def _fast_settings(monkeypatch):
    """Для всех тестов: max_retries=0, чтобы не ждать backoff."""
    monkeypatch.setenv("NUTRICLI_MAX_RETRIES", "0")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def make_settings(**overrides) -> Settings:
    """Фабрика Settings для unit-тестов ApiClient (не зависит от env)."""
    defaults = dict(
        contact_email="tests@example.org",
        max_retries=0,
        timeout=5.0,
        base_url="https://world.openfoodfacts.org",
    )
    defaults.update(overrides)
    return Settings(**defaults)


def product_response() -> httpx.Response:
    return httpx.Response(200, json=PRODUCT_PAYLOAD)


def search_response() -> httpx.Response:
    return httpx.Response(200, json=SEARCH_PAYLOAD)
