"""nutricli search — legacy-поиск /cgi/search.pl."""
from __future__ import annotations

from typing import Annotated

import typer
from rich.table import Table
from rich.text import Text

from nutricli.api import ApiClient
from nutricli.commands._common import GRADE_COLORS, console, echo_json, handle_errors, run
from nutricli.commands.errors import InputError
from nutricli.models import SearchResponse


def register(app: typer.Typer) -> None:
    @app.command()
    @handle_errors
    def search(
        query: Annotated[str, typer.Argument(help="Поисковый запрос")],
        page: Annotated[int, typer.Option("--page", min=1, help="Номер страницы (≥ 1)")] = 1,
        page_size: Annotated[
            int, typer.Option("--page-size", min=1, max=100, help="Строк на странице (1–100)")
        ] = 20,
        json_output: Annotated[bool, typer.Option("--json", help="Вывести сырой JSON")] = False,
    ) -> None:
        """Поиск продуктов в legacy-эндпоинте OFF (/cgi/search.pl)."""
        run(lambda client: _search(client, query, page, page_size, json_output))


async def _search(
    client: ApiClient, query: str, page: int, page_size: int, json_output: bool
) -> None:
    if not query.strip():
        raise InputError("Пустой поисковый запрос.")

    resp: SearchResponse = await client.search_legacy(
        term=query.strip(), page=page, page_size=page_size
    )
    if json_output:
        echo_json(resp.model_dump(by_alias=True))
        return
    if not resp.products:
        console.print("[yellow]Ничего не найдено.[/yellow]")
        return

    table = Table(title=f"«{query.strip()}» — найдено: {resp.count or len(resp.products)}")
    table.add_column("Штрих-код", style="cyan", no_wrap=True)
    table.add_column("Название")
    table.add_column("Бренд")
    table.add_column("Nutri-Score", justify="center")
    for hit in resp.products:
        grade = (hit.nutriscore_grade or "").upper()
        style = GRADE_COLORS.get(grade.lower(), "grey30")
        table.add_row(
            hit.code or "—",
            hit.product_name or "—",
            hit.brands or "—",
            Text(f" {grade} ", style=f"bold on {style}") if grade else "—",
        )
    console.print(table)
    console.print(f"[dim]Страница {resp.page or page}. Следующая: --page {page + 1}[/dim]")
