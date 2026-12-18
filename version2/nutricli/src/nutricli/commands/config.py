"""nutricli config show — настройки без секретов."""
from __future__ import annotations

import typer
from rich.table import Table

from nutricli import __version__
from nutricli.commands._common import console, handle_errors
from nutricli.config import get_settings


def register(app: typer.Typer) -> None:
    @app.command("show")
    @handle_errors
    def config_show() -> None:
        """Показать текущую конфигурацию (без секретов)."""
        s = get_settings()
        table = Table(title="Конфигурация nutricli")
        table.add_column("Параметр", style="bold")
        table.add_column("Значение")
        table.add_row("version", __version__)
        table.add_row("base_url", str(s.base_url))
        table.add_row("user_agent", s.user_agent)
        table.add_row("contact_email", s.contact_email)
        table.add_row("timeout", f"{s.timeout} с")
        table.add_row("product_interval", f"{s.product_interval} с")
        table.add_row("search_interval", f"{s.search_interval} с")
        table.add_row("max_retries", str(s.max_retries))
        table.add_row("verbose", str(s.verbose))
        console.print(table)
