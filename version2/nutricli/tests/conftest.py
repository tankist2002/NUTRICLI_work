"""Общие фикстуры и данные для тестов nutricli."""
from __future__ import annotations

from collections.abc import AsyncIterator

import pytest

from nutricli.api.client import ApiClient
from nutricli.config import get_settings

BASE = "https://off.test"
PRODUCT_CODE = "3017620422003"
PRODUCT_URL = f"{BASE}/api/v2/product/{PRODUCT_CODE}.json"

PRODUCT_OK = {
    "code": PRODUCT_CODE,
    "product_name": "Nutella",
    "brands": "Ferrero",
    "nutriscore_grade": "e",
    "nutriscore_score": 22,
    "nova_group": 4,
    "nutriments": {
        "energy-kcal_100g": 539,
        "fat_100g": 30.9,
        "saturated-fat_100g": 10.6,
        "carbohydrates_100g": 57.5,
        "sugars_100g": 56.3,
        "proteins_100g": 6.3,
        "salt_100g": 0.107,
        "fiber_100g": 3.3,
    },
    "ingredients_text": "сахар, пальмовое масло, лесной орех",
    "allergens_tags": ["en:nuts", "en:milk"],
    "additives_tags": [],
}


@pytest.fixture(autouse=True)
def off_env(monkeypatch):
    """Тестовый base_url, нулевые паузы лимитера и сброс кэша настроек для всех тестов."""
    monkeypatch.setenv("NUTRICLI_BASE_URL", BASE)
    monkeypatch.setenv("NUTRICLI_CONTACT_EMAIL", "test@example.com")
    monkeypatch.setenv("NUTRICLI_PRODUCT_INTERVAL", "0")
    monkeypatch.setenv("NUTRICLI_SEARCH_INTERVAL", "0")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
async def client(off_env) -> AsyncIterator[ApiClient]:
    async with ApiClient() as api:
        yield api
