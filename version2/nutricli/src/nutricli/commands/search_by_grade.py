"""nutricli search-by-grade — /api/v2/search с фильтром nutrition_grades_tags."""
from __future__ import annotations

from typing import Annotated, Optional

import typer
from rich.table import Table
from rich.text import Text

from nutricli.api import ApiClient
from nutricli.commands._common import (
    GRADE_COLORS,
    console,
    echo_json,
    handle_errors,
    run,
    validate_grades,
)
from nutricli.models import SearchResponse


def register(app: typer.Typer) -> None:
    @app.command("search-by-grade")
    @handle_errors
    def search_by_grade(
        grade: Annotated[str, typer.Option("--grade", "-g", help="Буквы a–e через запятую")],
        category: Annotated[Optional[str], typer.Option("--category", "-c", help="Категория-тег")] = None,
        page: Annotated[int, typer.Option("--page", min=1)] = 1,
        page_size: Annotated[int, typer.Option("--page-size", min=1, max=100)] = 20,
        json_output: Annotated[bool, typer.Option("--json", help="Вывести сырой JSON")] = False,
    ) -> None:
        """Продукты с заданными оценками Nutri-Score, лучшие первыми."""
        run(lambda client: _search(client, grade, category, page, page_size, json_output))


async def _search(
    client: ApiClient,
    grade: str,
    category: Optional[str],
    page: int,
    page_size: int,
    json_output: bool,
) -> None:
    grades = validate_grades(grade)  # InputError → exit 2, до сетевого запроса

    resp: SearchResponse = await client.search(
        categories=[category] if category else None,
        nutriscore_grades=grades,
        sort_by="nutriscore_score",  # по возрастанию score → лучшие первыми
        page=page,
        page_size=page_size,
    )
    if json_output:
        echo_json(resp.model_dump(by_alias=True))
        return
    if not resp.products:
        console.print(
            "[yellow]Ничего не найдено. У части продуктов Nutri-Score отсутствует.[/yellow]"
        )
        return

    table = Table(
        title=f"Оценки {', '.join(g.upper() for g in grades)} — найдено: {resp.count or len(resp.products)}"
    )
    table.add_column("Штрих-код", style="cyan", no_wrap=True)
    table.add_column("Название")
    table.add_column("Бренд")
    table.add_column("Nutri-Score", justify="center")
    for hit in resp.products:
        g = (hit.nutriscore_grade or "").upper()
        style = GRADE_COLORS.get(g.lower(), "grey30")
        table.add_row(
            hit.code or "—",
            hit.product_name or "—",
            hit.brands or "—",
            Text(f" {g} ", style=f"bold on {style}") if g else "—",
        )
    console.print(table)
