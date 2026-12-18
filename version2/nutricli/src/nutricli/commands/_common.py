"""Общие помощники команд: валидация, обработка ошибок, рендер."""
from __future__ import annotations

import asyncio
import functools
import json as _json
import traceback
from collections.abc import Coroutine, Callable
from typing import Any, TypeVar

import typer
from pydantic import ValidationError

from nutricli.api.client import ApiClient, ApiError
from nutricli.commands.errors import InputError, NutricliError

state: dict[str, bool] = {"debug": False}

GRADES = "abcde"
GRADE_COLORS: dict[str, str] = {
    "a": "green", "b": "green", "c": "yellow", "d": "red", "e": "red",
}

FIELD_LABELS: dict[str, str] = {
    "name": "Название",
    "brands": "Бренды",
    "energy": "Энергия, ккал/100 г",
    "fat": "Жиры, г/100 г",
    "satfat": "Насыщ. жиры, г/100 г",
    "carbs": "Углеводы, г/100 г",
    "sugars": "Сахара, г/100 г",
    "proteins": "Белки, г/100 г",
    "salt": "Соль, г/100 г",
    "fiber": "Клетчатка, г/100 г",
    "nova": "NOVA",
    "nutriscore": "Nutri-Score",
}

F = TypeVar("F", bound=Callable[..., Any])


def validate_code(code: str) -> str:
    code = code.strip()
    if not code.isdigit() or len(code) not in (8, 12, 13, 14):
        raise InputError("Штрих-код должен состоять из 8, 12, 13 или 14 цифр.")
    return code


def validate_grades(spec: str) -> list[str]:
    msg = "Оценки Nutri-Score: буквы a–e через запятую, например: --grade a,b"
    grades = [p.strip().lower() for p in spec.split(",")]
    # Строгая проверка: ровно один символ, иначе «ab» проходит как подстрока «abcde».
    if any(len(g) != 1 or g not in GRADES for g in grades):
        raise InputError(msg)
    return grades


def num(v: object) -> str:
    if v is None:
        return "—"
    if isinstance(v, bool):          # bool — подтип int, выводим как «да/нет»-значение
        return str(v)
    if isinstance(v, int | float):
        return f"{v:g}"
    return str(v)                    # строки (название, бренд) — как есть



def echo_json(data: Any) -> None:
    """Печать JSON в stdout (indent=2, ensure_ascii=False)."""
    typer.echo(_json.dumps(data, indent=2, ensure_ascii=False))


def handle_errors(fn: F) -> F:
    """Единый вывод ошибок: InputError → exit 2, ApiError → exit 1 (+ traceback при --debug)."""

    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return fn(*args, **kwargs)
        except InputError as exc:
            typer.secho(f"Ошибка ввода: {exc}", err=True, fg="yellow")
            raise typer.Exit(2) from exc
        except ValidationError as exc:
            typer.secho(
                f"Ошибка конфигурации: {exc.errors()[0]['msg']}",
                err=True,
                fg="yellow",
            )
            raise typer.Exit(2) from exc
        except ApiError as exc:
            typer.secho(f"Ошибка API: {exc}", err=True, fg="red")
            if state.get("debug"):
                typer.echo(traceback.format_exc(), err=True)
            raise typer.Exit(1) from exc

    return wrapper


def run_client(fn: Callable[[ApiClient], Coroutine[Any, Any, Any]]) -> Any:
    """Открывает клиент, выполняет корутину и корректно закрывает соединение."""

    async def _inner() -> Any:
        async with ApiClient() as client:
            return await fn(client)

    return asyncio.run(_inner())


# --- Совместимость со старыми командами -------------------------------------
from rich.console import Console

console = Console()      # вывод таблиц и карточек в stdout

fmt = num                # fmt(v) — форматирование числа или «—»
run = run_client         # run(fn) — открывает ApiClient, выполняет корутину, закрывает клиент

NOVA_LABELS: dict[int, str] = {
    1: "необработанные/натуральные продукты",
    2: "переработанные кулинарные ингредиенты",
    3: "переработанные продукты",
    4: "ультрапереработанные продукты",
}
