from __future__ import annotations

import time
from typing import Annotated

import typer
from rich.table import Table

from nutricli.api.exceptions import ApiError, InvalidInputError, ProductNotFound
from nutricli.app import app
from nutricli.commands.common import (
    client_scope,
    console,
    err_console,
    fmt_number,
    grade_text,
    handle_errors,
    nova_text,
    nutrient,
    require_barcode,
)
from nutricli.models import Product

COMPARE_DELAY_SECONDS = 1.0


@app.command()
@handle_errors
def compare(
    ctx: typer.Context,
    barcodes: Annotated[
        list[str],
        typer.Argument(help="Exactly two product barcodes."),
    ],
) -> None:
    """Compare two products side by side with a pause between requests."""
    if len(barcodes) != 2:
        raise InvalidInputError(
            f"compare requires exactly 2 barcodes, got {len(barcodes)}."
        )

    codes = [require_barcode(b) for b in barcodes]
    products: list[Product | None] = []

    with client_scope(ctx) as client:
        for index, code in enumerate(codes):
            if index > 0:
                time.sleep(COMPARE_DELAY_SECONDS)
            try:
                products.append(client.get_product(code))
            except ProductNotFound as exc:
                err_console.print(f"[yellow]Warning:[/] {exc}")
                products.append(None)

    if all(p is None for p in products):
        raise ApiError("Both products could not be retrieved.")

    table = Table(title="Product comparison", header_style="bold")
    table.add_column("Metric", style="cyan")
    for code, item in zip(codes, products):
        name = item.product_name if item and item.product_name else "not found"
        table.add_column(f"{name}\n{code}")

    table.add_row(
        "Nutri-Score",
        *[grade_text(p.nutrition_grades) if p else "—" for p in products],
    )
    table.add_row(
        "NOVA",
        *[nova_text(p.nova_group) if p else "—" for p in products],
    )
    table.add_row(
        "kcal/100g",
        *[fmt_number(nutrient(p, "energy_kcal")) for p in products],
    )
    table.add_row(
        "Protein/100g",
        *[fmt_number(nutrient(p, "proteins"), "g") for p in products],
    )
    table.add_row(
        "Fat/100g",
        *[fmt_number(nutrient(p, "fat"), "g") for p in products],
    )
    table.add_row(
        "Carbs/100g",
        *[fmt_number(nutrient(p, "carbohydrates"), "g") for p in products],
    )
    table.add_row(
        "Sugars/100g",
        *[fmt_number(nutrient(p, "sugars"), "g") for p in products],
    )
    table.add_row(
        "Salt/100g",
        *[fmt_number(nutrient(p, "salt"), "g") for p in products],
    )

    console.print(table)