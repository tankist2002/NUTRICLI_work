from __future__ import annotations

from typing import Annotated

import typer
from rich.panel import Panel
from rich.text import Text

from nutricli.app import app
from nutricli.commands.common import (
    client_scope,
    console,
    grade_text,
    handle_errors,
    nova_text,
    require_barcode,
)


@app.command()
@handle_errors
def nutriscore(
    ctx: typer.Context,
    barcode: Annotated[str, typer.Argument(help="Product barcode (8–14 digits).")],
) -> None:
    """Show Nutri-Score A–E and NOVA 1–4 with color coding."""
    code = require_barcode(barcode)
    with client_scope(ctx) as client:
        item = client.get_product(code)

    header = Text.assemble(
        (item.product_name or "Unknown product", "bold"),
        "  ",
        (item.code or code, "dim"),
    )
    console.print(Panel(header, title="Nutri-Score", border_style="cyan"))

    grade = (item.nutrition_grades or "").upper()
    if not grade and item.nutriscore_score is None:
        console.print("[yellow]Nutri-Score is not available for this product.[/]")
    else:
        score = item.nutriscore_score
        console.print(
            Text.assemble(
                "Nutri-Score: ",
                grade_text(item.nutrition_grades),
                f"   score: {score if score is not None else '—'}",
            )
        )

    if item.nova_group is not None:
        console.print(Text.assemble("NOVA group: ", nova_text(item.nova_group)))
    else:
        console.print("NOVA group: —")