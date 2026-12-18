# nutricli

Консольная утилита для анализа продуктов питания через открытый API
[Open Food Facts](https://world.openfoodfacts.org). Показывает КБЖУ,
Nutri-Score, NOVA, ищет продукты по названию, категориям и оценкам,
сравнивает продукты между собой.

Python 3.11+, асинхронный HTTP-клиент httpx, CLI на typer, вывод rich.

## Установка

```bash
git clone <repo-url> nutricli
cd nutricli
python -m venv .venv
.venv\Scripts\activate      # Windows
# source .venv/bin/activate # Linux/macOS
pip install -e .[dev]
```

## Конфигурация (.env)

Все параметры читаются из переменных окружения с префиксом `NUTRICLI_`
и имеют значения по умолчанию — работать можно без `.env` вовсе.
Файл `.env` кладётся в корень проекта.

| Переменная | По умолчанию | Описание |
|---|---|---|
| `NUTRICLI_BASE_URL` | `https://world.openfoodfacts.org` | Базовый URL API |
| `NUTRICLI_USER_AGENT_NAME` | `nutricli` | Имя в User-Agent |
| `NUTRICLI_CONTACT_EMAIL` | — | Контакт в User-Agent (OFF просит реальный) |
| `NUTRICLI_TIMEOUT` | `10.0` | Таймаут HTTP-запроса, с |
| `NUTRICLI_PRODUCT_INTERVAL` | `1.0` | Пауза между запросами продукта, с |
| `NUTRICLI_SEARCH_INTERVAL` | `3.0` | Пауза между поисковыми запросами, с |
| `NUTRICLI_MAX_RETRIES` | `3` | Число повторов при 429/5xx и сетевых ошибках |

Пример `.env`:

```
NUTRICLI_CONTACT_EMAIL=you@example.com
NUTRICLI_TIMEOUT=15
```

## Запуск

```bash
nutricli --help
```

## Команды

### `product` — карточка продукта по штрих-коду

```bash
nutricli product 3017620422003
nutricli product 3017620422003 --fields energy,sugars,salt --json
```

Показывает название, бренды, КБЖУ на 100 г, Nutri-Score, NOVA.
Допустимые поля: `name, brands, energy, fat, satfat, carbs, sugars,
proteins, salt, fiber, nova, nutriscore`. Неизвестное поле — ошибка
ввода (exit 2), запрос в API не отправляется.

### `search` — поиск по названию (legacy-эндпоинт)

```bash
nutricli search "cola" --page-size 5
nutricli search "cola" --page 2 --page-size 10
```

### `search-by-grade` — поиск по категориям и оценкам Nutri-Score

```bash
nutricli search-by-grade --grade a,b --category breakfast_cereals
nutricli search-by-grade --grade a --category en:snacks --page-size 20
```

Категории нормализуются: `breakfast_cereals` → `en:breakfast-cereals`;
если префикс `en:` указан явно, он сохраняется.

### `compare` — сравнение двух продуктов

```bash
nutricli compare 3017620422003 5449000000996
```

Принимает ровно два штрих-кода — иное число аргументов даёт exit 2.

### `analyze` — разбор одного продукта

```bash
nutricli analyze 3017620422003
```

### `nutriscore` — расшифровка оценки

```bash
nutricli nutriscore 3017620422003
```

### `config show` — текущая конфигурация

```bash
nutricli config show
```

### Общие опции

- `--json` — сырой JSON вместо таблицы (у всех команд с выводом данных);
- `--verbose` / `-v` — подробные логи в stderr;
- `--debug` — traceback при ошибке;
- `--version` — версия и выход.

## Endpoints

| Эндпоинт | Использование |
|---|---|
| `GET /api/v2/product/{code}.json` | Карточка продукта |
| `GET /api/v2/search` | Поиск по названию/категориям/оценкам |
| `GET /cgi/search.pl?json=1` | Legacy-поиск (команда `search`) |

Подробнее: [docs/api.md](docs/api.md).

## Лимиты и ретраи

- Между запросами продукта выдерживается пауза `product_interval` (1 с),
  между поисками — `search_interval` (3 с): лимитеры на клиенте.
- `429` — ретраи с учётом заголовка `Retry-After` (не дольше 5 с);
  после исчерпания попыток — ошибка API.
- `5xx` и сетевые ошибки — ретраи с экспоненциальной задержкой
  `1.5^n` (1 с, 1.5 с, 2.25 с...), максимум `max_retries` раз.
- `404` — сразу «не найдено», без ретраев.

## Обработка ошибок и коды выхода

| Ситуация | Код выхода | Сообщение |
|---|---|---|
| Неверный штрих-код, пустой запрос, плохие оценки, неизвестное поле | 2 | «Ошибка ввода: …» (stderr) |
| Неверные параметры конфигурации | 2 | «Ошибка конфигурации: …» |
| Продукт не найден (404 или `status: 0`) | 1 | «Ошибка API: …» |
| Превышен лимит запросов (429) | 1 | «Ошибка API: превышен лимит…» |
| Сетевая ошибка / 5xx после ретраев / неверный JSON | 1 | «Ошибка API: …» |

С `--debug` к сообщению добавляется полный traceback в stderr.

## Тесты

```bash
python -m pytest -v          # полный прогон (57 тестов)
python -m pytest -q          # компактно
python -m pytest --durations=10  # топ медленных
```

Сеть не используется: HTTP замокан через respx. Набор: API-клиент
(успех, User-Agent, 404, 429/500 с ретраями, таймаут, невалидный JSON,
параметры поиска), CLI (справка, версия, карточка, JSON, exit-коды),
валидация (штрих-коды, оценки, page-size, число аргументов compare).

## Структура

```
src/nutricli/
├── __init__.py          # версия пакета
├── main.py              # Typer-приложение, --version/--verbose/--debug
├── config.py            # Settings (pydantic-settings, NUTRICLI_*)
├── models.py            # Product, Nutriments, SearchHit, SearchResponse
├── utils/
│   └── logging.py       # setup_logging(verbose)
├── api/
│   └── client.py        # ApiClient: лимитеры, ретраи, разбор ответов
└── commands/
    ├── _common.py       # валидация, handle_errors, run, рендер-помощники
    ├── errors.py        # NutricliError, InputError
    ├── product.py
    ├── search.py
    ├── search_by_grade.py
    ├── compare.py
    ├── analyze.py
    ├── nutriscore.py
    └── config.py        # config show
tests/
├── test_api_client.py
├── test_cli.py
└── test_validation.py
```

## Ограничения

- Данные Open Food Facts заполняются сообществом: значения могут быть
  неполными, устаревшими или содержать ошибки —Nutri-Score и КБЖУ
  следует перепроверять на упаковке.
- **Не медицинская рекомендация.** Утилита не учитывает индивидуальные
  особенности здоровья, аллергии и диеты; для вопросов питания
  консультируйтесь с врачом или диетологом.
- Legacy-поиск `/cgi/search.pl` поддерживается «как есть» — OFF
  рекомендует переход на `/api/v2/search`.
- Рейт-лимиты соблюдены, но при интенсивном использовании OFF может
  ограничить доступ; правила вежливого использования описаны на сайте
  проекта OFF.

