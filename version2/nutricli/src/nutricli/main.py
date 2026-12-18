"""Typer-приложение nutricli: регистрация команд, --version, --verbose, --debug."""
from __future__ import annotations

import typer

from nutricli import __version__
from nutricli.commands import _common, analyze, compare, config as config_cmd
from nutricli.commands import nutriscore, product, search, search_by_grade
from nutricli.utils.logging import setup_logging

app = typer.Typer(
    name="nutricli",
    help="Анализ продуктов питания через открытый API Open Food Facts.",
    no_args_is_help=True,
)

config_app = typer.Typer(help="Работа с конфигурацией.", no_args_is_help=True)


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"nutricli {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Подробные логи в stderr."),
    debug: bool = typer.Option(False, "--debug", help="Traceback при ошибке."),
    version: bool = typer.Option(
        False,
        "--version",
        callback=_version_callback,
        is_eager=True,
        expose_value=False,
        help="Показать версию и выйти.",
    ),
) -> None:
    _common.state["debug"] = debug
    setup_logging(verbose=verbose)


app.add_typer(config_app, name="config")

for module in (product, analyze, nutriscore, compare, search, search_by_grade):
    module.register(app)
config_cmd.register(config_app)


if __name__ == "__main__":
    app()
