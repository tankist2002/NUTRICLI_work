from __future__ import annotations

import typer
from rich.table import Table

from nutricli.app import config_app
from nutricli.commands.common import (
    console,
    err_console,
    handle_errors,
    settings_from_ctx,
)


def _mask_email(email: str) -> str:
    local, _, domain = email.partition("@")
    if len(local) <= 2:
        masked_local = "*" * len(local)
    else:
        masked_local = local[0] + "*" * (len(local) - 2) + local[-1]
    return f"{masked_local}@{domain}" if domain else masked_local


@config_app.command("show")
@handle_errors
def config_show(ctx: typer.Context) -> None:
    """Show effective configuration (no secrets)."""
    settings = settings_from_ctx(ctx)

    table = Table(title="nutricli configuration", show_header=False)
    table.add_column("Setting", style="cyan")
    table.add_column("Value")

    table.add_row("Base URL", settings.base_url)
    table.add_row("User-Agent", settings.user_agent)
    table.add_row("Contact email", _mask_email(settings.contact_email))
    table.add_row("Timeout", f"{settings.timeout:g} s")
    table.add_row("Max retries", str(settings.max_retries))
    table.add_row("Verbose", str(settings.verbose))

    console.print(table)

    if settings.contact_email_is_placeholder:
        err_console.print(
            "[yellow]Warning:[/] NUTRICLI_CONTACT_EMAIL is still the placeholder "
            "address. Set a real contact before regular use."
        )
