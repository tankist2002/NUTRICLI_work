from __future__ import annotations

import logging
import sys

FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"
DATEFMT = "%H:%M:%S"


def setup_logging(*, verbose: bool = False) -> None:
    """Настраивает root-логгер 'nutricli' на stderr.

    Безопасно вызывать многократно. Формат не включает заголовки запроса,
    query и User-Agent — в лог не попадают e-mail и прочие секреты.
    """
    root = logging.getLogger("nutricli")

    for handler in list(root.handlers):
        root.removeHandler(handler)

    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter(FORMAT, datefmt=DATEFMT))

    level = logging.DEBUG if verbose else logging.WARNING
    root.setLevel(level)
    handler.setLevel(level)
    root.addHandler(handler)
    root.propagate = False


def get_logger(name: str) -> logging.Logger:
    """Логгер под namespace 'nutricli.<name>'."""
    return logging.getLogger(f"nutricli.{name}")
