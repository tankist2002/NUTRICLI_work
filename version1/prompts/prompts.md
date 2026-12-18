Запрос 1.
Проект: CLI-утилита nutricli на Python 3.11+ для анализа продуктов через
открытый REST API Open Food Facts (без ключа).
Стек: Typer, Rich, httpx, Pydantic v2, pydantic-settings, pytest, respx, ruff, mypy.
Требования: ≥7 команд/подкоманд, обработка ошибок, лимиты API
(15/мин product, 10/мин search), заголовок User-Agent: AppName/Version (email).
Команды: product, analyze, nutriscore, compare, search, search-by-grade,
config show, --version.
Отвечай в Markdown, с кодом и примерами.


Запрос 2.

Составь детальное ТЗ для nutricli:
1) цель и область применения;
2) таблица команд (аргументы, опции, пример, endpoint, ошибки);
3) работа с Open Food Facts API: endpoints, поля ответа, лимиты, 404/429/5xx;
4) стек, структура проекта, конфигурация, логирование;
5) тестирование;
6) README и документация;
7) риски.

Запрос 3.

Сгенерируй:
1) структуру каталогов проекта;
2) config.py на pydantic-settings (user_agent, contact_email, base_url, timeout, verbose) + .env.example;
3) utils/logging.py (stderr, уровень по --verbose, без секретов);
4) models.py: Pydantic v2-модели Product, Nutriments, SearchResponse (все поля Optional);
5) api/client.py: класс ApiClient на httpx с методами get_product, search, search_legacy;
   timeout, retry при 429/5xx, исключения ProductNotFound, RateLimitError, ApiError;
6) main.py на Typer с add_typer для вложенных групп и заглушками всех команд.


Запрос 4.

Реализуй файлы commands/*.py для всех 8 команд:
- product: таблица Rich (название, бренд, КБЖУ на 100 г, Nutri-Score, NOVA), опции --fields, --json;
- analyze: панель Rich с составом, аллергенами, добавками;
- nutriscore: цветной вывод A–E и NOVA 1–4;
- compare: сравнительная таблица двух продуктов, пауза между запросами;
- search: legacy cgi/search.pl, опции --page-size, --page, --json;
- search-by-grade: /api/v2/search с nutrition_grades_tags, валидация a–e;
- config show: вывод настроек без секретов;
- --version.
Единая обработка ошибок: пользовательские → exit 1, неверный ввод → exit 2,
--debug показывает traceback.


Запрос 5.

Напиши тесты:
1) tests/test_api_client.py (respx): успех, 404, 429, 500, timeout, невалидный JSON;
2) tests/test_cli.py (CliRunner): --help для всех команд, успешный product,
   неверный штрих-код, --json, config show;
3) тесты валидации: grade не a–e, пустой barcode, page_size ≤ 0.
Укажи ожидаемые коды возврата.

Запрос 6.

Напиши:
1) README.md: описание, установка, .env, запуск, все команды с примерами,
   используемые endpoints, лимиты, обработка ошибок, тесты, структура,
   ограничения (данные сообщества, не медицинская рекомендация);
2) docs/api.md: endpoints, параметры, примеры curl, поля ответа, коды ошибок.