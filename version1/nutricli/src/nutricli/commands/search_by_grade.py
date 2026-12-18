from __future__ import annotations

from typing import Annotated

import typer

from nutricli.app import app
from nutricli.commands.common import (
    client_scope,
    handle_errors,
    normalize_grade,
    render_search,
)


@app.command("search-by-grade")
@handle_errors
def search_by_grade(
    ctx: typer.Context,
    grade: Annotated[str, typer.Argument(help="Nutri-Score grade A–E.")],
    page: Annotated[int, typer.Option("--page", min=1, help="Page number.")] = 1,
    page_size: Annotated[
        int,
        typer.Option("--page-size", min=1, max=100, help="Results per page."),
    ] = 20,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Output the raw SearchResponse as JSON."),
    ] = False,
) -> None:
    """Search products by Nutri-Score grade via /api/v2/search."""
    normalized = normalize_grade(grade)

    with client_scope(ctx) as client:
        result = client.search(
            grade=normalized,
            page=page,
            page_size=page_size,
        )

    if as_json:
        typer.echo(
            result.model_dump_json(indent=2, exclude_none=True, by_alias=True)
        )
        return

    render_search(result, query=f"grade {normalized.upper()}")