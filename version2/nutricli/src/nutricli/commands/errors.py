"""Иерархия ошибок nutricli."""


class NutricliError(Exception):
    """Базовая ошибка приложения."""


class InputError(NutricliError):
    """Некорректный ввод пользователя (exit code 2)."""
