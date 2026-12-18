"""Тесты валидации входных данных CLI и клиента."""
from __future__ import annotations

import httpx
import pytest
import respx
from typer.testing import CliRunner

from nutricli.api.client import ApiClient, ApiError
from nutricli.commands._common import validate_code, validate_grades
from nutricli.commands.errors import InputError
from nutricli.main import app

from .conftest import PRODUCT_CODE

runner = CliRunner()


@pytest.mark.parametrize("bad", ["", "abc", "12345", "30176204220031234", "30-1762-04"])
def test_empty_or_bad_barcode_exits_2(bad: str) -> None:
    assert runner.invoke(app, ["product", bad]).exit_code == 2


def test_validate_code_ok() -> None:
    assert validate_code(PRODUCT_CODE) == PRODUCT_CODE


@pytest.mark.parametrize("bad", ["", "abc", "1.5", "30176204220031234", "3017-6204"])
def test_validate_code_raises_input_error(bad: str) -> None:
    with pytest.raises(InputError):
        validate_code(bad)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("a", ["a"]), ("A", ["a"]), ("a,b", ["a", "b"]), (" a , b ", ["a", "b"])],
)
def test_validate_grades_ok(raw: str, expected: list[str]) -> None:
    assert validate_grades(raw) == expected


@pytest.mark.parametrize("bad", ["x", "a,f", "", "a,,b", "1", "ab"])
def test_validate_grades_raises(bad: str) -> None:
    with pytest.raises(InputError):
        validate_grades(bad)


@respx.mock(assert_all_called=False)
def test_bad_grade_exits_2_without_request() -> None:
    route = respx.get("/api/v2/search").mock(return_value=httpx.Response(200, json={}))
    for bad in ("x", "a,f", "1", "a,", "aa"):
        result = runner.invoke(app, ["search-by-grade", "--grade", bad])
        assert result.exit_code == 2, bad
        assert "a–e" in result.stderr
    assert route.call_count == 0


def test_page_size_zero_rejected_by_click() -> None:
    assert runner.invoke(app, ["search", "cola", "--page-size", "0"]).exit_code == 2


def test_compare_wrong_number_of_codes_exits_2() -> None:
    assert runner.invoke(app, ["compare", "3017620422003"]).exit_code == 2


def test_search_empty_query_exits_2() -> None:
    assert runner.invoke(app, ["search", "   "]).exit_code == 2


@respx.mock
async def test_client_rejects_bad_barcode_before_request(client: ApiClient) -> None:
    with pytest.raises(ApiError):
        await client.get_product("abc")
