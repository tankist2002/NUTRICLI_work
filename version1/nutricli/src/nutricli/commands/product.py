from __future__ import annotations

from typing import Annotated, Callable

import typer
from rich.table import Table
from rich.text import Text

from nutricli.api.exceptions import InvalidInputError
from nutricli.app import app
from nutricli.commands.common import (
    client_scope,
    console,
    fmt_number,
    grade_text,
    handle_errors,
    nova_text,
    nutrient,
    require_barcode,
)
from nutricli.models import Product

FIELD_SPECS: dict[str, tuple[str, Callable[[Product], str | Text]]] = {
    "name":       ("Product",       lambda p: p.product_name or "—"),
    "brand":      ("Brand",         lambda p: p.brands or "—"),
    "code":       ("Code",          lambda p: p.code or "—"),
    "kcal":       ("kcal/100g",     lambda p: fmt_number(nutrient(p, "energy_kcal"))),
    "protein":    ("Protein/100g",  lambda p: fmt_number(nutrient(p, "proteins"), "g")),
    "fat":        ("Fat/100g",      lambda p: fmt_number(nutrient(p, "fat"), "g")),
    "carbs":      ("Carbs/100g",    lambda p: fmt_number(nutrient(p, "carbohydrates"), "g")),
    "sugars":     ("Sugars/100g",   lambda p: fmt_number(nutrient(p, "sugars"), "g")),
    "salt":       ("Salt/100g",     lambda p: fmt_number(nutrient(p, "salt"), "g")),
    "fiber":      ("Fiber/100g",    lambda p: fmt_number(nutrient(p, "fiber"), "g")),
    "nutriscore": ("Nutri-Score",   lambda p: grade_text(p.nutrition_grades)),
    "nova":       ("NOVA",          lambda p: nova_text(p.nova_group)),
}

DEFAULT_FIELDS: tuple[str, ...] = (
    "name", "brand", "kcal", "protein", "fat", "carbs", "nutriscore", "nova",
)


def _parse_fields(spec: str | None) -> list[str]:
    if spec is None:
        return list(DEFAULT_FIELDS)
    parsed = [f.strip().lower() for f in spec.split(",") if f.strip()]
    if not parsed:
        raise InvalidInputError("--fields must select at least one field.")
    unknown = sorted(set(parsed) - FIELD_SPECS.keys())
    if unknown:
        allowed = ", ".join(sorted(FIELD_SPECS))
        raise InvalidInputError(
            f"Unknown fields: {', '.join(unknown)}. Allowed: {allowed}."
        )
    return parsed


@app.command()
@handle_errors
def product(
    ctx: typer.Context,
    barcode: Annotated[str, typer.Argument(help="Product barcode (8–14 digits).")],
    fields: Annotated[
        str | None,
        typer.Option(
            "--fields",
            help="Comma-separated columns. Allowed: name, brand, code, kcal, "
                 "protein, fat, carbs, sugars, salt, fiber, nutriscore, nova.",
        ),
    ] = None,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Output the full product as JSON."),
    ] = False,
) -> None:
    """Show product name, brand, KBJU per 100 g, Nutri-Score and NOVA."""
    if as_json and fields is not None:
        raise InvalidInputError("--fields and --json cannot be used together.")

    selected = _parse_fields(fields)
    code = require_barcode(barcode)

    with client_scope(ctx) as client:
        item = client.get_product(code)

    if as_json:
        # by_alias=True сохраняет «сырые» ключи Open Food Facts
        # (energy-kcal_100g, saturated-fat_100g и т.п.).
        typer.echo(
            item.model_dump_json(indent=2, exclude_none=True, by_alias=True)
        )
        return

    table = Table(title=f"Product {item.code or code}", show_lines=False)
    for key in selected:
        header, _ = FIELD_SPECS[key]
        table.add_column(header)
    table.add_row(*[FIELD_SPECS[key][1](item) for key in selected])
    console.print(table)