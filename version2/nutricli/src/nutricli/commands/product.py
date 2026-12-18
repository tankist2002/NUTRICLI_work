"""nutricli product — карточка продукта."""
from __future__ import annotations

from typing import Annotated, Callable, Optional

import typer
from rich.table import Table
from rich.text import Text

from nutricli.api import ApiClient
from nutricli.commands._common import (
    GRADE_COLORS,
    console,
    echo_json,
    fmt,
    handle_errors,
    run,
    validate_code,
)
from nutricli.commands.errors import InputError
from nutricli.models import Product

# Ключ → (заголовок, getter). Порядок = порядок в таблице.
FIELD_COLUMNS: dict[str, tuple[str, Callable[[Product], object]]] = {
    "name":       ("Название",     lambda p: p.product_name),
    "brands":     ("Бренд",        lambda p: p.brands),
    "energy":     ("Ккал/100 г",   lambda p: p.nutriments.energy_kcal_100g if p.nutriments else None),
    "fat":        ("Жиры, г",      lambda p: p.nutriments.fat_100g if p.nutriments else None),
    "satfat":     ("Насыщ., г",    lambda p: p.nutriments.saturated_fat_100g if p.nutriments else None),
    "carbs":      ("Углеводы, г",  lambda p: p.nutriments.carbohydrates_100g if p.nutriments else None),
    "sugars":     ("Сахара, г",    lambda p: p.nutriments.sugars_100g if p.nutriments else None),
    "proteins":   ("Белки, г",     lambda p: p.nutriments.proteins_100g if p.nutriments else None),
    "salt":       ("Соль, г",      lambda p: p.nutriments.salt_100g if p.nutriments else None),
    "fiber":      ("Клетчатка, г", lambda p: p.nutriments.fiber_100g if p.nutriments else None),
    "nova":       ("NOVA",         lambda p: p.nova_group),
    "nutriscore": ("Nutri-Score",  lambda p: (p.nutriscore_grade or "").upper() or None),
}

DEFAULT_FIELDS = "name,brands,energy,fat,satfat,carbs,sugars,proteins,salt,nova,nutriscore"


def register(app: typer.Typer) -> None:
    @app.command("product")
    @handle_errors
    def product(
        code: Annotated[str, typer.Argument(help="Штрих-код EAN/GTIN")],
        fields: Annotated[
            Optional[str],
            typer.Option("--fields", help="Поля через запятую: " + ",".join(FIELD_COLUMNS)),
        ] = None,
        json_output: Annotated[bool, typer.Option("--json", help="Вывести сырой JSON")] = False,
    ) -> None:
        """Карточка продукта: КБЖУ на 100 г, Nutri-Score, NOVA."""
        run(lambda client: _show(client, code, fields, json_output))


def _parse_fields(fields: Optional[str]) -> list[str]:
    if fields is None:
        return DEFAULT_FIELDS.split(",")
    keys = [k.strip() for k in fields.split(",") if k.strip()]
    unknown = [k for k in keys if k not in FIELD_COLUMNS]
    if unknown:
        raise InputError(
            f"Неизвестные поля: {', '.join(unknown)}. "
            f"Доступно: {', '.join(FIELD_COLUMNS)}"
        )
    return keys


async def _show(
    client: ApiClient, code: str, fields: Optional[str], json_output: bool
) -> None:
    validate_code(code)  # InputError → exit 2, до сетевого запроса
    keys = _parse_fields(fields)

    product = await client.get_product(code)
    if json_output:
        echo_json(product.model_dump(by_alias=True))
        return

    table = Table(title=f"{product.product_name or 'Продукт'} · {code}")
    table.add_column("Показатель", style="bold")
    table.add_column("Значение", justify="right")
    for key in keys:
        label, getter = FIELD_COLUMNS[key]
        value = getter(product)
        cell: object = fmt(value)
        if key == "nutriscore" and isinstance(value, str) and value.lower() in GRADE_COLORS:
            cell = Text(f" {value} ", style=f"bold white on {GRADE_COLORS[value.lower()]}")
        table.add_row(label, cell)
    console.print(table)
