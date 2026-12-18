"""nutricli compare — сравнение двух продуктов."""
from __future__ import annotations

from typing import Annotated, Callable

import typer
from rich.table import Table
from rich.text import Text

from nutricli.api import ApiClient
from nutricli.commands._common import GRADE_COLORS, console, fmt, run, validate_code
from nutricli.commands.errors import InputError
from nutricli.models import Product

ROWS: list[tuple[str, Callable[[Product], object]]] = [
    ("Ккал/100 г",   lambda p: p.nutriments.energy_kcal_100g if p.nutriments else None),
    ("Жиры, г",      lambda p: p.nutriments.fat_100g if p.nutriments else None),
    ("Насыщ., г",    lambda p: p.nutriments.saturated_fat_100g if p.nutriments else None),
    ("Углеводы, г",  lambda p: p.nutriments.carbohydrates_100g if p.nutriments else None),
    ("Сахара, г",    lambda p: p.nutriments.sugars_100g if p.nutriments else None),
    ("Белки, г",     lambda p: p.nutriments.proteins_100g if p.nutriments else None),
    ("Соль, г",      lambda p: p.nutriments.salt_100g if p.nutriments else None),
    ("Клетчатка, г", lambda p: p.nutriments.fiber_100g if p.nutriments else None),
]


from nutricli.commands._common import GRADE_COLORS, console, fmt, handle_errors, run, validate_code

def register(app: typer.Typer) -> None:
    @app.command()
    @handle_errors
    def compare(
        codes: Annotated[list[str], typer.Argument(help="Ровно 2 штрих-кода")],
    ) -> None:
        """Сравнительная таблица двух продуктов (запросы — последовательно, с паузой)."""
        run(lambda client: _compare(client, codes))


async def _compare(client: ApiClient, codes: list[str]) -> None:
    if len(codes) != 2:
        raise InputError("compare принимает ровно 2 штрих-кода.")
    left_code, right_code = (validate_code(c) for c in codes)

    # Последовательно: лимитер клиента сам выдержит паузу ≥ product_interval.
    left: Product = await client.get_product(left_code)
    right: Product = await client.get_product(right_code)

    def header(p: Product) -> Text:
        grade = (p.nutriscore_grade or "?").upper()
        color = GRADE_COLORS.get(grade.lower(), "grey30")
        return Text(f"{p.product_name or p.code}\n{p.code}\n") + Text(
            grade, style=f"bold on {color}"
        )

    table = Table(title="Сравнение", show_lines=True)
    table.add_column("Показатель", style="bold")
    table.add_column(header(left), justify="center")
    table.add_column(header(right), justify="center")
    table.add_row("Бренд", fmt(left.brands), fmt(right.brands))
    table.add_row("NOVA", fmt(left.nova_group), fmt(right.nova_group))
    for label, getter in ROWS:
        table.add_row(label, fmt(getter(left)), fmt(getter(right)))
    console.print(table)
