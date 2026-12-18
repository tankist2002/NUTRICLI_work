from __future__ import annotations

from typing import Annotated

import typer

from nutricli import __version__
from nutricli.config import get_settings
from nutricli.utils.logging import setup_logging

app = typer.Typer(
    name="nutricli",
    help="Analyze food products using the Open Food Facts API.",
    no_args_is_help=True,
    add_completion=False,
    rich_markup_mode="rich",
)

config_app = typer.Typer(
    help="Inspect nutricli configuration.",
    no_args_is_help=True,
)
app.add_typer(config_app, name="config")


def _version_callback(value: bool | None) -> None:
    if value:
        typer.echo(f"nutricli {__version__}")
        raise typer.Exit()


@app.callback()
def root(
    ctx: typer.Context,
    version: Annotated[
        bool | None,
        typer.Option(
            "--version",
            callback=_version_callback,
            is_eager=True,
            help="Show the version and exit.",
        ),
    ] = None,
    verbose: Annotated[
        bool,
        typer.Option(
            "--verbose", "-v", help="Enable verbose (DEBUG) logging to stderr."
        ),
    ] = False,
    debug: Annotated[
        bool,
        typer.Option(
            "--debug", help="Show tracebacks on error (also enables verbose logging)."
        ),
    ] = False,
) -> None:
    """Analyze food products using the Open Food Facts API."""
    settings = get_settings()
    setup_logging(verbose=verbose or settings.verbose or debug)

    ctx.ensure_object(dict)
    ctx.obj["settings"] = settings
    ctx.obj["debug"] = debug
    ctx.obj["verbose"] = verbose or settings.verbose or debug


# Регистрация команд — импорт в конце, чтобы избежать циклов.
from nutricli import commands as _commands  # noqa: E402,F401
