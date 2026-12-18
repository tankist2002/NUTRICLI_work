from __future__ import annotations

from typing import Annotated

import typer
from rich.panel import Panel
from rich.text import Text

from nutricli.app import app
from nutricli.commands.common import (
    client_scope,
    console,
    handle_errors,
    require_barcode,
)


def _panel_or_empty(
    body: str | None, *, title: str, empty_msg: str, border: str
) -> None:
    if body:
        console.print(Panel(body, title=title, border_style=border))
    else:
        console.print(Panel(f"[dim]{empty_msg}[/]", title=title, border_style="dim"))


@app.command()
@handle_errors
def analyze(
    ctx: typer.Context,
    barcode: Annotated[str, typer.Argument(help="Product barcode (8–14 digits).")],
) -> None:
    """Show ingredients, allergens, traces and additives in panels."""
    code = require_barcode(barcode)
    with client_scope(ctx) as client:
        item = client.get_product(code)

    header = Text.assemble(
        (item.product_name or "Unknown product", "bold"),
        "  ",
        (item.code or code, "dim"),
    )
    if item.brands:
        header.append(f"\n{item.brands}", style="dim")
    console.print(Panel(header, title="Product", border_style="cyan"))

    _panel_or_empty(
        item.ingredients_text,
        title="Ingredients",
        empty_msg="No ingredients information available.",
        border="green",
    )

    _panel_or_empty(
        ", ".join(item.allergens_tags) if item.allergens_tags else None,
        title="Allergens",
        empty_msg="No allergens listed.",
        border="yellow",
    )

    _panel_or_empty(
        ", ".join(item.traces_tags) if item.traces_tags else None,
        title="Traces",
        empty_msg="No traces listed.",
        border="yellow",
    )

    _panel_or_empty(
        ", ".join(item.additives_tags) if item.additives_tags else None,
        title="Additives",
        empty_msg="No additives listed.",
        border="red",
    )

    console.print(
        "[dim]Community-contributed data from Open Food Facts. "
        "Not medical or dietary advice.[/]"
    )
