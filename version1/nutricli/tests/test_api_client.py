from __future__ import annotations

import httpx
import pytest
import respx

from nutricli.api.client import ApiClient
from nutricli.api.exceptions import ApiError, ProductNotFound, RateLimitError
from tests.conftest import (
    LEGACY_URL,
    PRODUCT_PAYLOAD,
    PRODUCT_URL,
    SEARCH_PAYLOAD,
    SEARCH_URL,
    make_settings,
    product_response,
    search_response,
)

# --------------------------------------------------------------------------
# get_product — успех и User-Agent
# --------------------------------------------------------------------------

@respx.mock
def test_get_product_success_sends_user_agent():
    route = respx.get(PRODUCT_URL).mock(return_value=product_response())

    with ApiClient(make_settings()) as client:
        product = client.get_product("3017620422003")

    assert product.code == "3017620422003"
    assert product.product_name == "Nutella"
    assert product.brands == "Ferrero"
    assert product.nutrition_grades == "e"
    assert product.nova_group == 4
    assert product.nutriments is not None
    assert product.nutriments.energy_kcal == 539
    assert product.nutriments.proteins == 6.3

    request = route.calls.last.request
    ua = request.headers["User-Agent"]
    assert ua.startswith("nutricli/")
    assert "tests@example.org" in ua


# --------------------------------------------------------------------------
# get_product — 404 / status:0 → ProductNotFound (exit 1 в CLI)
# --------------------------------------------------------------------------

@respx.mock
def test_get_product_http_404_raises_product_not_found():
    respx.get(PRODUCT_URL).mock(return_value=httpx.Response(404))

    with ApiClient(make_settings()) as client:
        with pytest.raises(ProductNotFound) as exc_info:
            client.get_product("3017620422003")

    assert exc_info.value.status_code == 404


@respx.mock
def test_get_product_status_zero_raises_product_not_found():
    respx.get(PRODUCT_URL).mock(return_value=httpx.Response(200, json={"status": 0}))

    with ApiClient(make_settings()) as client:
        with pytest.raises(ProductNotFound, match="not found in Open Food Facts"):
            client.get_product("3017620422003")


# --------------------------------------------------------------------------
# get_product — 429 → RateLimitError (exit 1 в CLI)
# --------------------------------------------------------------------------

@respx.mock
def test_get_product_429_exhausted_raises_rate_limit():
    respx.get(PRODUCT_URL).mock(return_value=httpx.Response(429))

    with ApiClient(make_settings(max_retries=0)) as client:
        with pytest.raises(RateLimitError) as exc_info:
            client.get_product("3017620422003")

    assert exc_info.value.status_code == 429


@respx.mock
def test_get_product_429_then_200_retries_and_succeeds(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda _: None)

    respx.get(PRODUCT_URL).mock(
        side_effect=[
            httpx.Response(429, headers={"Retry-After": "1"}),
            product_response(),
        ]
    )

    with ApiClient(make_settings(max_retries=1)) as client:
        product = client.get_product("3017620422003")

    assert product.product_name == "Nutella"


# --------------------------------------------------------------------------
# get_product — 500 → ApiError (exit 1 в CLI)
# --------------------------------------------------------------------------

@respx.mock
def test_get_product_500_exhausted_raises_api_error():
    respx.get(PRODUCT_URL).mock(return_value=httpx.Response(503))

    with ApiClient(make_settings(max_retries=0)) as client:
        with pytest.raises(ApiError) as exc_info:
            client.get_product("3017620422003")

    assert exc_info.value.status_code == 503


@respx.mock
def test_get_product_500_then_200_retries_and_succeeds(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda _: None)

    respx.get(PRODUCT_URL).mock(
        side_effect=[httpx.Response(500), product_response()]
    )

    with ApiClient(make_settings(max_retries=1)) as client:
        product = client.get_product("3017620422003")

    assert product.product_name == "Nutella"


# --------------------------------------------------------------------------
# get_product — timeout → ApiError
# --------------------------------------------------------------------------

def test_get_product_timeout_raises_api_error():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.TimeoutException("read timeout", request=request)

    transport = httpx.MockTransport(handler)

    with ApiClient(make_settings(max_retries=0), transport=transport) as client:
        with pytest.raises(ApiError, match="timed out"):
            client.get_product("3017620422003")


# --------------------------------------------------------------------------
# get_product — невалидный JSON → ApiError
# --------------------------------------------------------------------------

@respx.mock
def test_get_product_invalid_json_raises_api_error():
    respx.get(PRODUCT_URL).mock(
        return_value=httpx.Response(200, content=b"<html>not json</html>")
    )

    with ApiClient(make_settings(max_retries=0)) as client:
        with pytest.raises(ApiError, match="Invalid JSON"):
            client.get_product("3017620422003")


@respx.mock
def test_get_product_json_array_raises_api_error():
    respx.get(PRODUCT_URL).mock(
        return_value=httpx.Response(200, json=["unexpected"])
    )

    with ApiClient(make_settings(max_retries=0)) as client:
        with pytest.raises(ApiError, match="Unexpected JSON payload"):
            client.get_product("3017620422003")


# --------------------------------------------------------------------------
# search (v2) и search_legacy
# --------------------------------------------------------------------------

@respx.mock
def test_search_legacy_success():
    route = respx.get(LEGACY_URL).mock(return_value=search_response())

    with ApiClient(make_settings()) as client:
        result = client.search_legacy("nutella", page=1, page_size=10)

    assert result.count == 1
    assert result.products is not None
    assert result.products[0].product_name == "Nutella"

    params = route.calls.last.request.url.params
    assert params["search_terms"] == "nutella"
    assert params["json"] == "1"
    assert params["page_size"] == "10"


@respx.mock
def test_search_v2_success():
    route = respx.get(SEARCH_URL).mock(return_value=search_response())

    with ApiClient(make_settings()) as client:
        result = client.search(grade="a", page=2, page_size=5)

    assert result.products is not None
    assert result.products[0].product_name == "Nutella"

    params = route.calls.last.request.url.params
    assert params["nutrition_grades_tags"] == "a"
    assert params["page"] == "2"
    assert params["page_size"] == "5"


def test_search_v2_without_filters_raises():
    with ApiClient(make_settings()) as client:
        with pytest.raises(ApiError, match="At least one search filter"):
            client.search()


def test_search_v2_invalid_grade_raises():
    with ApiClient(make_settings()) as client:
        with pytest.raises(ApiError, match="Invalid Nutri-Score grade"):
            client.search(grade="x")


def test_search_legacy_empty_query_raises():
    with ApiClient(make_settings()) as client:
        with pytest.raises(ApiError, match="must not be empty"):
            client.search_legacy("   ")


# --------------------------------------------------------------------------
# Модели — терпимость к неполным данным
# --------------------------------------------------------------------------

@respx.mock
def test_get_product_tolerates_missing_fields():
    minimal = {"status": 1, "product": {"code": "12345678"}}
    respx.get("https://world.openfoodfacts.org/api/v2/product/12345678").mock(
        return_value=httpx.Response(200, json=minimal)
    )

    with ApiClient(make_settings()) as client:
        product = client.get_product("12345678")

    assert product.code == "12345678"
    assert product.product_name is None
    assert product.nutrition_grades is None
    assert product.nova_group is None
    assert product.nutriments is None