from __future__ import annotations

from typing import Annotated

import typer

from nutricli.api.exceptions import InvalidInputError
from nutricli.app import app
from nutricli.commands.common import (
    client_scope,
    handle_errors,
    render_search,
)


@app.command()
@handle_errors
def search(
    ctx: typer.Context,
    query: Annotated[str, typer.Argument(help="Full-text search query.")],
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
    """Search products by full-text query via legacy cgi/search.pl."""
    clean_query = query.strip()
    if not clean_query:
        raise InvalidInputError("Search query must not be empty.")

    with client_scope(ctx) as client:
        result = client.search_legacy(clean_query, page=page, page_size=page_size)

    if as_json:
        typer.echo(
            result.model_dump_json(indent=2, exclude_none=True, by_alias=True)
        )
        return

    render_search(result, query=clean_query)