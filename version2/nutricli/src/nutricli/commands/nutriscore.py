"""nutricli nutriscore — цветной Nutri-Score и NOVA."""
from __future__ import annotations

from typing import Annotated

import typer
from rich.panel import Panel
from rich.text import Text

from nutricli.api import ApiClient
from nutricli.commands._common import (
    GRADE_COLORS,
    NOVA_LABELS,
    console,
    handle_errors,
    run,
    validate_code,
)


def register(app: typer.Typer) -> None:
    @app.command()
    @handle_errors
    def nutriscore(
        code: Annotated[str, typer.Argument(help="Штрих-код продукта")],
    ) -> None:
        """Nutri-Score A–E и NOVA 1–4."""
        run(lambda client: _show(client, code))


async def _show(client: ApiClient, code: str) -> None:
    validate_code(code)
    product = await client.get_product(code)

    grade = (product.nutriscore_grade or "").lower()
    if grade in GRADE_COLORS:
        badge = Text(f" {grade.upper()} ", style=f"bold white on {GRADE_COLORS[grade]}")
        score = (
            f"  ·  score {product.nutriscore_score}"
            if product.nutriscore_score is not None
            else ""
        )
    else:
        badge = Text(" — ", style="bold white on grey30")
        score = ""
        console.print("[yellow]У этого продукта нет оценки Nutri-Score.[/yellow]")

    nova = product.nova_group
    nova_line = (
        f"NOVA {nova} — {NOVA_LABELS.get(nova, 'нет данных')}"
        if nova
        else "NOVA: нет данных"
    )

    console.print(Panel(
        Text(f"{product.product_name or code} · {code}\n\n") + badge
        + Text(score + "\n\n" + nova_line),
        title="Nutri-Score",
    ))
