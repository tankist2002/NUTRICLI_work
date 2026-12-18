"""Логирование nutricli: только stderr, уровень задаётся --verbose / NUTRICLI_VERBOSE.

Модуль называется logging.py, но благодаря абсолютным импортам (Python 3)
`import logging` внутри него подтягивает стандартный модуль, а не себя.
"""
from __future__ import annotations

import logging
import sys

_LOGGER_NAME = "nutricli"

_FMT_VERBOSE = "%(levelname)s %(name)s:%(module)s:%(lineno)d — %(message)s"
_FMT_QUIET = "%(levelname)s %(message)s"


def setup_logging(verbose: bool = False) -> None:
    """Инициализация логгера nutricli.

    - поток — только stderr: stdout зарезервирован под результат команды;
    - verbose=False → WARNING (ошибки видны, остальное молчит);
    - verbose=True  → DEBUG (URL запросов, статусы, ретраи, лимитеры).
    """
    logger = logging.getLogger(_LOGGER_NAME)
    logger.setLevel(logging.DEBUG if verbose else logging.WARNING)
    logger.propagate = False

    # Сбрасываем хендлеры — setup может вызываться повторно (например, в тестах).
    logger.handlers.clear()

    handler = logging.StreamHandler(stream=sys.stderr)
    handler.setFormatter(logging.Formatter(_FMT_VERBOSE if verbose else _FMT_QUIET))
    logger.addHandler(handler)


def get_logger(name: str | None = None) -> logging.Logger:
    """Логгер-потомок nutricli: logger = get_logger(__name__)."""
    if name and name.startswith(_LOGGER_NAME):
        return logging.getLogger(name)
    return logging.getLogger(f"{_LOGGER_NAME}.{name}" if name else _LOGGER_NAME)
