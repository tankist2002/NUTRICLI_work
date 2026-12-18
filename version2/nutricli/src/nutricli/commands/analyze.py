"""nutricli analyze — состав, аллергены, добавки."""
from __future__ import annotations

from typing import Annotated

import typer
from rich.panel import Panel
from rich.text import Text

from nutricli.api import ApiClient
from nutricli.commands._common import console, fmt, handle_errors, run, validate_code
from nutricli.models import Product


def register(app: typer.Typer) -> None:
    @app.command()
    @handle_errors
    def analyze(
        code: Annotated[str, typer.Argument(help="Штрих-код продукта")],
    ) -> None:
        """Состав, аллергены, пищевые добавки (E-индексы)."""
        run(lambda client: _analyze(client, code))


def _clean_tag(tag: str) -> str:
    # "en:sulphur-dioxide-and-sulphites" → "sulphur dioxide and sulphites"
    if ":" in tag:
        tag = tag.split(":", 1)[1]
    return tag.replace("-", " ")


async def _analyze(client: ApiClient, code: str) -> None:
    validate_code(code)

    product: Product = await client.get_product(code)

    body = Text()
    body.append("Состав\n", style="bold")
    body.append(product.ingredients_text or "нет данных")
    body.append("\n\nАллергены\n", style="bold")
    allergens = product.allergens or ", ".join(
        _clean_tag(t) for t in (product.allergens_tags or [])
    )
    body.append(allergens if allergens else "не указаны")

    additives = product.additives_tags or []
    body.append(f"\n\nДобавки ({len(additives)})\n", style="bold")
    if additives:
        e_codes = [t.split("-", 1)[-1].upper() for t in additives]
        body.append(", ".join(e_codes))
    else:
        body.append("не указаны")

    title = f"{product.product_name or code} · {code}"
    console.print(Panel(body, title=title, border_style="cyan"))
    console.print(f"[dim]NOVA:[/dim] {fmt(product.nova_group)}")
