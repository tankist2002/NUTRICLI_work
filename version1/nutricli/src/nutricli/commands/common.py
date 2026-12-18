from __future__ import annotations

import functools
from contextlib import contextmanager
from typing import Any, Callable, Iterator, TypeVar

import typer
from rich.console import Console
from rich.markup import escape
from rich.table import Table
from rich.text import Text

from nutricli.api.client import ApiClient
from nutricli.api.exceptions import ApiError, InvalidInputError
from nutricli.config import Settings, get_settings
from nutricli.models import Product, SearchResponse

console = Console()
err_console = Console(stderr=True)

F = TypeVar("F", bound=Callable[..., Any])

GRADE_COLORS: dict[str, str] = {
    "A": "bold green",
    "B": "green",
    "C": "yellow",
    "D": "dark_orange",
    "E": "bold red",
}

NOVA_COLORS: dict[int, str] = {
    1: "bold green",
    2: "green",
    3: "dark_orange",
    4: "bold red",
}

VALID_GRADES = frozenset({"a", "b", "c", "d", "e"})


# --------------------------------------------------------------------------
# Error handling
# --------------------------------------------------------------------------

def _looks_like_ctx(obj: Any) -> bool:
    """True, если объект похож на click/typer Context.

    Не используем isinstance(obj, typer.Context): в новых версиях Typer
    typer.Context — отдельный подкласс click.Context, тогда как Click в
    рантайме создаёт экземпляры базового click.Context. В таком случае
    isinstance(base_instance, sub_class) даёт False и ctx «теряется».
    Duck-typing обходит эту несовместимость и работает в любой версии.
    """
    return (
        hasattr(obj, "obj")
        and hasattr(obj, "parent")
        and hasattr(obj, "params")
    )


def _find_ctx(
    args: tuple[Any, ...],
    kwargs: dict[str, Any],
) -> Any | None:
    """Находит контекст Typer/Click среди аргументов вызова команды.

    Typer/Click могут передавать ctx как первый позиционный аргумент
    (механизм pass_context) либо как keyword-аргумент с именем «ctx»
    (зависит от версии). Пробуем оба варианта и как fallback — любой
    keyword-аргумент, похожий на контекст.
    """
    if args and _looks_like_ctx(args[0]):
        return args[0]

    ctx = kwargs.get("ctx")
    if _looks_like_ctx(ctx):
        return ctx

    for value in kwargs.values():
        if _looks_like_ctx(value):
            return value

    return None


def _is_debug(ctx: Any | None) -> bool:
    """True, если в цепочке ctx → ctx.parent нашёлся obj['debug'] == True.

    Подкоманда не всегда наследует obj родителя (зависит от версии Typer),
    поэтому поднимаемся по цепочке до первого контекста с нужным ключом.
    """
    current = ctx
    while current is not None:
        obj = getattr(current, "obj", None)
        if isinstance(obj, dict) and "debug" in obj:
            return bool(obj["debug"])
        current = getattr(current, "parent", None)
    return False


def handle_errors(func: F) -> F:
    """Единая обработка ошибок для всех команд.

    * InvalidInputError → exit 2 (неверный ввод пользователя)
    * ApiError и его подклассы → exit 1 (API/сеть/404/429)
    * --debug → печатает traceback вместо короткого сообщения
    """

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        ctx = _find_ctx(args, kwargs)
        debug = _is_debug(ctx)
        try:
            return func(*args, **kwargs)
        except InvalidInputError as exc:
            if debug:
                console.print_exception()
            else:
                err_console.print(f"[bold red]Invalid input:[/] {exc}")
            raise typer.Exit(code=2) from exc
        except ApiError as exc:
            if debug:
                console.print_exception()
            else:
                err_console.print(f"[bold red]Error:[/] {exc}")
            raise typer.Exit(code=1) from exc

    return wrapper  # type: ignore[return-value]


# --------------------------------------------------------------------------
# Client / settings helpers
# --------------------------------------------------------------------------

def settings_from_ctx(ctx: Any) -> Settings:
    """Ищет Settings в obj по цепочке ctx.parent; fallback — get_settings()."""
    current = ctx
    while current is not None:
        obj = getattr(current, "obj", None)
        if isinstance(obj, dict) and "settings" in obj:
            return obj["settings"]
        current = getattr(current, "parent", None)
    return get_settings()


@contextmanager
def client_scope(ctx: Any) -> Iterator[ApiClient]:
    client = ApiClient(settings_from_ctx(ctx))
    try:
        yield client
    finally:
        client.close()


# --------------------------------------------------------------------------
# Input validation
# --------------------------------------------------------------------------

def require_barcode(barcode: str) -> str:
    clean = barcode.strip()
    if not clean.isdigit() or not (8 <= len(clean) <= 14):
        raise InvalidInputError(
            f"Invalid barcode {barcode!r}: expected 8–14 digits."
        )
    return clean


def normalize_grade(grade: str) -> str:
    normalized = grade.strip().lower()
    if normalized not in VALID_GRADES:
        raise InvalidInputError(
            f"Invalid Nutri-Score grade {grade!r}: expected A–E."
        )
    return normalized


# --------------------------------------------------------------------------
# Formatting
# --------------------------------------------------------------------------

def fmt_number(value: float | None, unit: str = "") -> str:
    if value is None:
        return "—"
    text = f"{value:.1f}"
    if text.endswith(".0"):
        text = text[:-2]
    return f"{text} {unit}".strip() if unit else text


def grade_text(grade: str | None) -> Text:
    normalized = (grade or "?").upper()
    return Text(normalized, style=GRADE_COLORS.get(normalized, "bold white"))


def nova_text(nova: int | None) -> Text | str:
    if nova is None:
        return "—"
    return Text(str(nova), style=NOVA_COLORS.get(nova, "bold white"))


def nutrient(product: Product | None, attr: str) -> float | None:
    if product is None or product.nutriments is None:
        return None
    return getattr(product.nutriments, attr, None)


def render_search(result: SearchResponse, *, query: str | None = None) -> None:
    title = f'Search results for "{query}"' if query else "Search results"
    products = result.products or []
    count = result.count if result.count is not None else len(products)
    console.print(f"[bold]{escape(title)}[/] — {count} found")

    if not products:
        console.print("[yellow]No products found.[/]")
        return

    table = Table(header_style="bold")
    table.add_column("Code")
    table.add_column("Product")
    table.add_column("Brand")
    table.add_column("Nutri-Score")
    table.add_column("NOVA")

    for p in products:
        table.add_row(
            p.code or "—",
            p.product_name or "—",
            p.brands or "—",
            grade_text(p.nutrition_grades),
            nova_text(p.nova_group),
        )

    console.print(table)

    if result.page and result.page_size and result.count:
        total_pages = (result.count - 1) // result.page_size + 1
        console.print(
            f"[dim]Page {result.page} of {total_pages} "
            f"(page size {result.page_size})[/]"
        )