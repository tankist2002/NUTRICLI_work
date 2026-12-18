"""Юнит-тесты ApiClient: ретраи, конверты, лимитер, нормализация категорий."""
from __future__ import annotations

import httpx
import pytest
import respx

from nutricli.api.client import ApiClient, ApiError, ProductNotFound, RateLimitError

from .conftest import PRODUCT_CODE, PRODUCT_OK, PRODUCT_URL


def _mock_product(status: int = 200, **kwargs) -> respx.Route:
    return respx.get(PRODUCT_URL).mock(return_value=httpx.Response(status, **kwargs))


@respx.mock
async def test_get_product_success(client: ApiClient) -> None:
    _mock_product(json=PRODUCT_OK)
    p = await client.get_product(PRODUCT_CODE)
    assert p.product_name == "Nutella"
    assert p.nutriscore_grade == "e"
    assert p.nova_group == 4


@respx.mock
async def test_get_product_sends_user_agent(client: ApiClient) -> None:
    route = _mock_product(json=PRODUCT_OK)
    await client.get_product(PRODUCT_CODE)
    assert route.calls.last.request.headers["user-agent"].startswith("nutricli/")


@respx.mock
async def test_get_product_http_404(client: ApiClient) -> None:
    _mock_product(404)
    with pytest.raises(ProductNotFound):
        await client.get_product(PRODUCT_CODE)


@respx.mock
async def test_get_product_status_zero(client: ApiClient) -> None:
    # OFF часто отвечает 200 + {"status": 0} — считаем это «не найдено».
    _mock_product(json={"status": 0, "status_verbose": "product not found"})
    with pytest.raises(ProductNotFound):
        await client.get_product(PRODUCT_CODE)


@respx.mock
async def test_429_retries_then_success(client: ApiClient) -> None:
    client._retries = 2
    route = respx.get(PRODUCT_URL).mock(side_effect=[
        httpx.Response(429, headers={"Retry-After": "0"}),  # ждём 0 с — тест быстрый
        httpx.Response(200, json=PRODUCT_OK),
    ])
    p = await client.get_product(PRODUCT_CODE)
    assert p.product_name == "Nutella"
    assert route.call_count == 2


@respx.mock
async def test_429_exhausted_retries(client: ApiClient) -> None:
    client._retries = 2
    respx.get(PRODUCT_URL).mock(side_effect=[
        httpx.Response(429, headers={"Retry-After": "0"}) for _ in range(3)
    ])
    with pytest.raises(RateLimitError):
        await client.get_product(PRODUCT_CODE)


@respx.mock
async def test_500_retries_then_success(client: ApiClient) -> None:
    client._retries = 1
    respx.get(PRODUCT_URL).mock(side_effect=[
        httpx.Response(500),
        httpx.Response(200, json=PRODUCT_OK),
    ])
    p = await client.get_product(PRODUCT_CODE)
    assert p.product_name == "Nutella"


@respx.mock
async def test_500_exhausted_retries(client: ApiClient) -> None:
    client._retries = 1
    respx.get(PRODUCT_URL).mock(side_effect=[httpx.Response(500) for _ in range(2)])
    with pytest.raises(ApiError, match="500"):
        await client.get_product(PRODUCT_CODE)


@respx.mock
async def test_timeout_raises_api_error(client: ApiClient) -> None:
    client._retries = 0  # без ретраев — тест мгновенный
    respx.get(PRODUCT_URL).mock(side_effect=httpx.ConnectTimeout("timed out"))
    with pytest.raises(ApiError, match="Сетевая ошибка"):
        await client.get_product(PRODUCT_CODE)


@respx.mock
async def test_timeout_retries_once(client: ApiClient) -> None:
    client._retries = 1  # пауза 1.5**0 = 1 с — приемлемо для одного теста
    respx.get(PRODUCT_URL).mock(side_effect=[
        httpx.ConnectTimeout("timed out"),
        httpx.Response(200, json=PRODUCT_OK),
    ])
    p = await client.get_product(PRODUCT_CODE)
    assert p.product_name == "Nutella"


@respx.mock
async def test_invalid_json_raises_api_error(client: ApiClient) -> None:
    _mock_product(content=b"<html>service unavailable</html>")
    with pytest.raises(ApiError, match="JSON"):
        await client.get_product(PRODUCT_CODE)


@respx.mock
async def test_search_sends_expected_params(client: ApiClient) -> None:
    route = respx.get("/api/v2/search").mock(return_value=httpx.Response(200, json={
        "count": 2, "page": 1, "page_size": 20,
        "products": [
            {"code": "1", "product_name": "A", "brands": "B", "nutriscore_grade": "a"},
            {"code": "2", "product_name": "C", "brands": None, "nutriscore_grade": None},
        ],
    }))
    resp = await client.search(
        categories=["breakfast_cereals"],
        nutriscore_grades=["A", "B"],  # регистр нормализуем
        sort_by="nutriscore_score",
    )
    params = route.calls.last.request.url.params
    assert params["categories_tags"] == "en:breakfast-cereals"  # нормализация тега
    assert params["nutrition_grades_tags"] == "a,b"
    assert params["sort_by"] == "nutriscore_score"
    assert params["fields"] == "code,product_name,brands,nutriscore_grade"
    assert resp.count == 2
    assert resp.products[0].code == "1"
    assert resp.products[1].brands is None


@respx.mock
async def test_category_tag_with_explicit_prefix_untouched(client: ApiClient) -> None:
    route = respx.get("/api/v2/search").mock(
        return_value=httpx.Response(200, json={"count": 0, "products": []})
    )
    await client.search(categories=["fr:biscuits"])
    assert route.calls.last.request.url.params["categories_tags"] == "fr:biscuits"


@respx.mock
async def test_search_legacy_sends_json_flag(client: ApiClient) -> None:
    route = respx.get("/cgi/search.pl").mock(return_value=httpx.Response(200, json={
        "count": 1, "page": 1, "page_size": 20,
        "products": [{"code": "1", "product_name": "Cola"}],
    }))
    resp = await client.search_legacy(term="cola")
    params = route.calls.last.request.url.params
    assert params["json"] == "1"
    assert params["search_terms"] == "cola"
    assert resp.products[0].product_name == "Cola"


@respx.mock
async def test_search_rejects_page_size_out_of_range(client: ApiClient) -> None:
    with pytest.raises(ApiError):
        await client.search(page_size=0)
    with pytest.raises(ApiError):
        await client.search(page_size=1000)
