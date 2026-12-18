from __future__ import annotations

import json

import httpx
import pytest
import respx
from typer.testing import CliRunner

from nutricli.app import app
from tests.conftest import (
    LEGACY_URL,
    PRODUCT_PAYLOAD,
    PRODUCT_URL,
    PRODUCT_URL_2,
    SEARCH_PAYLOAD,
    SEARCH_URL,
    product_response,
    search_response,
)

runner = CliRunner()


# --------------------------------------------------------------------------
# --help для всех команд и групп
# --------------------------------------------------------------------------

@pytest.mark.parametrize(
    "args",
    [
        ["--help"],
        ["product", "--help"],
        ["analyze", "--help"],
        ["nutriscore", "--help"],
        ["compare", "--help"],
        ["search", "--help"],
        ["search-by-grade", "--help"],
        ["config", "--help"],
        ["config", "show", "--help"],
    ],
)
def test_help_exits_zero(args):
    result = runner.invoke(app, args)
    assert result.exit_code == 0, result.output


def test_version_flag():
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert "nutricli" in result.output
    assert "0.1.0" in result.output


# --------------------------------------------------------------------------
# product — успешный сценарий
# --------------------------------------------------------------------------

@respx.mock
def test_product_success_renders_table():
    respx.get(PRODUCT_URL).mock(return_value=product_response())

    result = runner.invoke(app, ["product", "3017620422003"])

    assert result.exit_code == 0, result.output
    assert "Nutella" in result.output
    assert "Ferrero" in result.output
    assert "539" in result.output
    assert "6.3" in result.output


@respx.mock
def test_product_custom_fields():
    respx.get(PRODUCT_URL).mock(return_value=product_response())

    result = runner.invoke(
        app,
        ["product", "3017620422003", "--fields", "name,nutriscore,nova"],
    )

    assert result.exit_code == 0, result.output
    assert "Nutella" in result.output
    assert "kcal/100g" not in result.output


@respx.mock
def test_product_json_output_is_parseable():
    respx.get(PRODUCT_URL).mock(return_value=product_response())

    result = runner.invoke(app, ["product", "3017620422003", "--json"])

    assert result.exit_code == 0, result.output
    payload = json.loads(result.output)
    assert payload["code"] == "3017620422003"
    assert payload["product_name"] == "Nutella"
    assert payload["nutriments"]["energy-kcal_100g"] == 539


@respx.mock
def test_product_not_found_exits_1():
    respx.get(PRODUCT_URL).mock(return_value=httpx.Response(404))

    result = runner.invoke(app, ["product", "3017620422003"])

    assert result.exit_code == 1
    assert "Error:" in result.output or "not found" in result.output.lower()


# --------------------------------------------------------------------------
# analyze / nutriscore
# --------------------------------------------------------------------------

@respx.mock
def test_analyze_renders_ingredients_and_allergens():
    payload = {
        **PRODUCT_PAYLOAD,
        "product": {
            **PRODUCT_PAYLOAD["product"],
            "ingredients_text": "Sugar, palm oil, hazelnuts",
            "allergens_tags": ["en:milk", "en:nuts"],
            "additives_tags": ["en:e322"],
        },
    }
    respx.get(PRODUCT_URL).mock(return_value=httpx.Response(200, json=payload))

    result = runner.invoke(app, ["analyze", "3017620422003"])

    assert result.exit_code == 0, result.output
    assert "Sugar, palm oil, hazelnuts" in result.output
    assert "en:milk" in result.output
    assert "en:e322" in result.output


@respx.mock
def test_nutriscore_renders_grade_and_nova():
    respx.get(PRODUCT_URL).mock(return_value=product_response())

    result = runner.invoke(app, ["nutriscore", "3017620422003"])

    assert result.exit_code == 0, result.output
    assert "Nutri-Score" in result.output
    assert "E" in result.output
    assert "NOVA group" in result.output


# --------------------------------------------------------------------------
# compare
# --------------------------------------------------------------------------

@respx.mock
def test_compare_two_products(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda _: None)

    respx.get(PRODUCT_URL).mock(return_value=product_response())
    respx.get(PRODUCT_URL_2).mock(return_value=httpx.Response(404))

    result = runner.invoke(app, ["compare", "3017620422003", "8076809513692"])

    assert result.exit_code == 0, result.output
    assert "Nutella" in result.output
    assert "Nutri-Score" in result.output


# --------------------------------------------------------------------------
# search / search-by-grade
# --------------------------------------------------------------------------

@respx.mock
def test_search_legacy_success():
    respx.get(LEGACY_URL).mock(return_value=search_response())

    result = runner.invoke(app, ["search", "nutella"])

    assert result.exit_code == 0, result.output
    assert "Nutella" in result.output


@respx.mock
def test_search_json():
    respx.get(LEGACY_URL).mock(return_value=search_response())

    result = runner.invoke(app, ["search", "nutella", "--json"])

    assert result.exit_code == 0, result.output
    payload = json.loads(result.output)
    assert payload["count"] == 1
    assert payload["products"][0]["code"] == "3017620422003"


@respx.mock
def test_search_by_grade_success():
    route = respx.get(SEARCH_URL).mock(return_value=search_response())

    result = runner.invoke(app, ["search-by-grade", "a"])

    assert result.exit_code == 0, result.output
    assert route.calls.last.request.url.params["nutrition_grades_tags"] == "a"


# --------------------------------------------------------------------------
# config show
# --------------------------------------------------------------------------

def test_config_show_lists_settings():
    result = runner.invoke(app, ["config", "show"])

    assert result.exit_code == 0, result.output
    assert "Base URL" in result.output
    assert "User-Agent" in result.output
    assert "nutricli/" in result.output
    assert "Timeout" in result.output


# --------------------------------------------------------------------------
# --debug
# --------------------------------------------------------------------------

@respx.mock
def test_debug_prints_traceback_instead_of_short_message(monkeypatch):
    from nutricli.commands import common

    calls: list[bool] = []
    original = common.console.print_exception

    def spy(*args, **kwargs):
        calls.append(True)
        return original(*args, **kwargs)

    monkeypatch.setattr(common.console, "print_exception", spy)

    respx.get(PRODUCT_URL).mock(return_value=httpx.Response(404))

    result = runner.invoke(app, ["--debug", "product", "3017620422003"])

    assert result.exit_code == 1
    assert calls, "print_exception was not called under --debug"