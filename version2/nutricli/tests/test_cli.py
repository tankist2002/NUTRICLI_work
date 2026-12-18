"""Тесты CLI: Typer-приложение + CliRunner, сеть замокана respx."""
from __future__ import annotations

import json

import httpx
import pytest
import respx
from typer.testing import CliRunner

from nutricli.main import app

from .conftest import BASE, PRODUCT_CODE, PRODUCT_OK, PRODUCT_URL

runner = CliRunner()


def invoke(*args: str):
    return runner.invoke(app, list(args))


@pytest.mark.parametrize(
    "argv",
    [
        ["--help"],
        ["product", "--help"],
        ["analyze", "--help"],
        ["nutriscore", "--help"],
        ["compare", "--help"],
        ["search", "--help"],
        ["search-by-grade", "--help"],
        ["config", "--help"],
    ],
)
def test_help_exits_zero(argv: list[str]) -> None:
    assert invoke(*argv).exit_code == 0


def test_version() -> None:
    result = invoke("--version")
    assert result.exit_code == 0
    assert "0.1.0" in result.output


@respx.mock
def test_product_success() -> None:
    respx.get(PRODUCT_URL).mock(return_value=httpx.Response(200, json=PRODUCT_OK))
    result = invoke("product", PRODUCT_CODE)
    assert result.exit_code == 0
    assert "Nutella" in result.output
    assert "Ferrero" in result.output


@respx.mock
def test_product_json_output_is_valid_json() -> None:
    respx.get(PRODUCT_URL).mock(return_value=httpx.Response(200, json=PRODUCT_OK))
    result = invoke("product", PRODUCT_CODE, "--json")
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert data["product_name"] == "Nutella"


@respx.mock
def test_product_unknown_field_exits_2_without_request() -> None:
    route = respx.get(PRODUCT_URL).mock(return_value=httpx.Response(200, json=PRODUCT_OK))
    result = invoke("product", PRODUCT_CODE, "--fields", "name,bogus")
    assert result.exit_code == 2
    assert "bogus" in result.stderr
    assert route.call_count == 0


@respx.mock
def test_config_show() -> None:
    result = invoke("config", "show")
    assert result.exit_code == 0
    assert BASE in result.output


@respx.mock
def test_product_not_found_exits_1() -> None:
    respx.get(PRODUCT_URL).mock(
        return_value=httpx.Response(200, json={"status": 0, "status_verbose": "nope"})
    )
    result = invoke("product", PRODUCT_CODE)
    assert result.exit_code == 1
    assert "не найден" in result.stderr


@respx.mock
def test_rate_limit_exits_1() -> None:
    respx.get(PRODUCT_URL).mock(
        return_value=httpx.Response(429, headers={"Retry-After": "0"})
    )
    result = invoke("product", PRODUCT_CODE)
    assert result.exit_code == 1
    assert "лимит" in result.stderr.lower()


@respx.mock
def test_debug_shows_traceback() -> None:
    respx.get(PRODUCT_URL).mock(return_value=httpx.Response(200, json={"status": 0}))
    result = invoke("--debug", "product", PRODUCT_CODE)
    assert result.exit_code == 1
    assert "Traceback" in result.stderr
