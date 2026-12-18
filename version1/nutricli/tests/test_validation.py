from __future__ import annotations

import pytest
from typer.testing import CliRunner

from nutricli.app import app

runner = CliRunner()


# --------------------------------------------------------------------------
# grade не a–e → exit 2
# --------------------------------------------------------------------------


@pytest.mark.parametrize("grade", ["x", "z", "ab", "0", "AA"])
def test_search_by_grade_invalid(grade: str):
    result = runner.invoke(app, ["search-by-grade", grade])
    assert result.exit_code == 2, result.output


# --------------------------------------------------------------------------
# пустой / невалидный barcode → exit 2
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "barcode",
    [
        "",
        "   ",
        "12",
        "abc",
        "1234567",
        "123456789012345",
    ],
)
def test_product_invalid_barcode(barcode: str):
    result = runner.invoke(app, ["product", barcode])
    assert result.exit_code == 2, result.output


# --------------------------------------------------------------------------
# page_size ≤ 0 → exit 2
# --------------------------------------------------------------------------


@pytest.mark.parametrize("size", ["0", "-1", "-10"])
def test_search_page_size_invalid(size: str):
    result = runner.invoke(app, ["search", "q", "--page-size", size])
    assert result.exit_code == 2, result.output


@pytest.mark.parametrize("size", ["0", "-1"])
def test_search_by_grade_page_size_invalid(size: str):
    result = runner.invoke(app, ["search-by-grade", "a", "--page-size", size])
    assert result.exit_code == 2, result.output


# --------------------------------------------------------------------------
# page ≤ 0 → exit 2
# --------------------------------------------------------------------------


def test_search_page_zero_invalid():
    result = runner.invoke(app, ["search", "q", "--page", "0"])
    assert result.exit_code == 2, result.output


# --------------------------------------------------------------------------
# прочие неверные комбинации
# --------------------------------------------------------------------------


def test_empty_search_query():
    result = runner.invoke(app, ["search", "   "])
    assert result.exit_code == 2, result.output


@pytest.mark.parametrize(
    "args",
    [
        ["compare", "3017620422003"],
        ["compare"],
        ["compare", "1", "2", "3"],
    ],
)
def test_compare_wrong_argument_count(args):
    result = runner.invoke(app, args)
    assert result.exit_code == 2, result.output


def test_fields_and_json_conflict():
    result = runner.invoke(
        app,
        ["product", "3017620422003", "--fields", "name", "--json"],
    )
    assert result.exit_code == 2, result.output


def test_unknown_field_in_fields():
    result = runner.invoke(app, ["product", "3017620422003", "--fields", "foo"])
    assert result.exit_code == 2, result.output


def test_fields_empty_list():
    result = runner.invoke(app, ["product", "3017620422003", "--fields", ","])
    assert result.exit_code == 2, result.output


# --------------------------------------------------------------------------
# --debug сохраняет код возврата
# --------------------------------------------------------------------------


def test_debug_preserves_exit_code_for_validation():
    result = runner.invoke(app, ["--debug", "search-by-grade", "x"])
    assert result.exit_code == 2
