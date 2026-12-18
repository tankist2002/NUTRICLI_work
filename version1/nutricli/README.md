# 1. README.md

```markdown
# nutricli

CLI-утилита для анализа продуктов питания через открытый REST API
[Open Food Facts](https://world.openfoodfacts.org) (без API-ключа).

## Возможности

- 7 команд/подкоманд: `product`, `analyze`, `nutriscore`, `compare`,
  `search`, `search-by-grade`, `config show`;
- цветной вывод через **Rich** (таблицы, панели, бейджи Nutri-Score);
- асинхронный HTTP-клиент на **httpx**;
- строгая валидация штрихкодов и оценок Nutri-Score;
- единая обработка ошибок с кодами возврата;
- JSON-вывод для интеграции (`--json`);
- конфигурация через `.env` и переменные окружения.

## Установка

Требуется Python **3.11+**.

```bash
pipx install nutricli
# или
pip install nutricli
```

Для разработки:

```bash
git clone <repo-url>
cd nutricli
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

## Конфигурация (.env)

Скопируйте шаблон и отредактируйте:

```bash
cp env.example .env
```

```dotenv
# Идентификация клиента (User-Agent)
NUTRICLI_CONTACT_EMAIL=mikemaus2002@gmail.com
# NUTRICLI_USER_AGENT=nutricli/0.1.0 (mikemaus2002@gmail.com)

# Сеть
NUTRICLI_BASE_URL=https://world.openfoodfacts.org
NUTRICLI_TIMEOUT=10.0
NUTRICLI_MAX_RETRIES=3

# Логирование
NUTRICLI_VERBOSE=false
```

Все переменные имеют префикс `NUTRICLI_`. Переменные окружения имеют приоритет над `.env`.

| Переменная | По умолчанию | Описание |
|---|---|---|
| `NUTRICLI_CONTACT_EMAIL` | `nutricli@example.org` | Email в User-Agent |
| `NUTRICLI_USER_AGENT` | `nutricli/0.1.0 (<email>)` | Полный User-Agent |
| `NUTRICLI_BASE_URL` | `https://world.openfoodfacts.org` | Базовый URL API |
| `NUTRICLI_TIMEOUT` | `10.0` | Таймаут запроса (сек) |
| `NUTRICLI_MAX_RETRIES` | `3` | Retry на 429/5xx |
| `NUTRICLI_VERBOSE` | `false` | DEBUG-логи в stderr |

## Запуск

```bash
nutricli --help
nutricli --version
nutricli --verbose product 3017620422003
nutricli --debug analyze 3017620422003
```

## Команды

### `nutricli product BARCODE [--fields ...] [--json]`

Карточка продукта: название, бренд, КБЖУ на 100 г, Nutri-Score, NOVA.

```bash
nutricli product 3017620422003
nutricli product 3017620422003 --fields name,brands,energy,nutriscore,nova
nutricli product 3017620422003 --json
```

Допустимые поля: `name, brands, energy, fat, satfat, carbs, sugars, proteins, salt, fiber, nova, nutriscore`.

### `nutricli analyze BARCODE`

Панели: состав, аллергены, следы, добавки.

```bash
nutricli analyze 3017620422003
```

### `nutricli nutriscore BARCODE`

Цветной Nutri-Score A–E и NOVA 1–4.

```bash
nutricli nutriscore 3017620422003
```

### `nutricli compare BARCODE1 BARCODE2`

Сравнительная таблица двух продуктов. Между запросами — пауза 1 с (лимит API).

```bash
nutricli compare 3017620422003 8076809513692
```

Если один из продуктов не найден — выводится предупреждение, сравнение продолжается со вторым.

### `nutricli search QUERY [--page N] [--page-size N] [--json]`

Full-text поиск через legacy `cgi/search.pl`.

```bash
nutricli search "oat milk"
nutricli search "chocolate" --page 2 --page-size 50
nutricli search "milk" --json
```

### `nutricli search-by-grade GRADE [--page N] [--page-size N] [--json]`

Поиск продуктов с заданной оценкой Nutri-Score через `/api/v2/search`.

```bash
nutricli search-by-grade a
nutricli search-by-grade C --page-size 10
nutricli search-by-grade b --json
```

`GRADE` — одна буква `a–e` (регистр не важен).

### `nutricli config show`

Показать действующую конфигурацию без секретов (email маскируется).

```bash
nutricli config show
```

### Глобальные опции

| Опция | Описание |
|---|---|
| `--version` | Версия |
| `--verbose` / `-v` | DEBUG-логи в stderr |
| `--debug` | Traceback вместо короткого сообщения |

## Используемые endpoints

| Команда | Метод | Endpoint | Назначение |
|---|---|---|---|
| `product`, `analyze`, `nutriscore`, `compare` | GET | `/api/v2/product/{barcode}` | Данные продукта |
| `search` | GET | `/cgi/search.pl` | Legacy full-text поиск |
| `search-by-grade` | GET | `/api/v2/search` | Поиск с фильтром `nutrition_grades_tags` |

Подробное описание параметров, ответов и кодов ошибок — в [`docs/api.md`](docs/api.md).

## Лимиты Open Food Facts

- **15** product-запросов в минуту на IP;
- **10** search-запросов в минуту на IP;
- при превышении — `429 Too Many Requests`, клиент делает retry (`NUTRICLI_MAX_RETRIES`).

`compare` специально выдерживает паузу 1 с между запросами, чтобы не упираться в лимит.

## Обработка ошибок

| Код возврата | Значение |
|---|---|
| `0` | Успех |
| `1` | Ошибка API: 404, 429, 5xx, сеть, таймаут, битый JSON |
| `2` | Неверный ввод: битый barcode, grade, конфликт опций, `--page 0` |

При `--debug` вместо короткого сообщения печатается traceback.

## Тесты

```bash
pytest
```

Покрытие — unit-тесты на валидацию, обработку ошибок, парсинг полей и рендер
(минимум 5–10 тестов, покрытие > 60%).

Линтеры и типизация:

```bash
ruff check src tests
mypy src
```

## Структура проекта

```
nutricli/
├── src/nutricli/
│   ├── __init__.py
│   ├── main.py                 # точка входа, глобальные опции
│   ├── config.py               # Settings (pydantic-settings)
│   ├── models.py               # Pydantic-модели Product, SearchResponse
│   ├── api/
│   │   ├── __init__.py
│   │   ├── client.py           # ApiClient (httpx, async)
│   │   └── exceptions.py       # ApiError, InvalidInputError, ProductNotFound
│   └── commands/
│       ├── __init__.py
│       ├── common.py           # handle_errors, client_scope, рендер
│       ├── analyze.py
│       ├── compare.py
│       ├── config.py
│       ├── nutriscore.py
│       ├── product.py
│       ├── search.py
│       └── search_by_grade.py
├── tests/
├── docs/
│   └── api.md
├── env.example
├── pyproject.toml
└── README.md
```

## Ограничения

- Данные Open Food Facts **краудсорсинговые** — возможны пропуски, опечатки и устаревшие значения.
- Утилита **не даёт медицинских или диетологических рекомендаций** и не заменяет консультацию специалиста.
- Nutri-Score и NOVA могут отсутствовать у части продуктов — команды корректно выводят «—» или предупреждение.
- Лимиты API могут меняться со стороны Open Food Facts.

## Лицензия

MIT
```

---

# 2. docs/api.md

```markdown
# API nutricli

`nutricli` использует публичный REST API
[Open Food Facts](https://world.openfoodfacts.org). API-ключ не требуется,
но обязателен осмысленный `User-Agent` с контактным email.

## Базовый URL

```
https://world.openfoodfacts.org
```

Переопределяется через `NUTRICLI_BASE_URL`.

## Аутентификация

Не требуется. Идентификация клиента — через заголовок `User-Agent`:

```
User-Agent: nutricli/0.1.0 (mikemaus2002@gmail.com)
```

Формируется из `NUTRICLI_USER_AGENT` или `nutricli/<version> (<NUTRICLI_CONTACT_EMAIL>)`.

## Общие заголовки

| Заголовок | Значение |
|---|---|
| `User-Agent` | `nutricli/<version> (<email>)` |
| `Accept` | `application/json` |

---

## 1. Получение продукта

```
GET /api/v2/product/{barcode}
```

Используется командами `product`, `analyze`, `nutriscore`, `compare`.

### Параметры пути

| Параметр | Тип | Описание |
|---|---|---|
| `barcode` | string | 8, 12, 13 или 14 цифр (EAN/GTIN) |

### Пример curl

```bash
curl -s \
  -H "User-Agent: nutricli/0.1.0 (mikemaus2002@gmail.com)" \
  "https://world.openfoodfacts.org/api/v2/product/3017620422003"
```

### Поля ответа (используемые)

| Поле | Тип | Описание |
|---|---|---|
| `code` | string | Штрихкод |
| `product_name` | string | Название |
| `brands` | string | Бренды |
| `ingredients_text` | string | Состав |
| `allergens` | string | Аллергены (текст) |
| `allergens_tags` | string[] | Теги аллергенов (`en:milk` и т.п.) |
| `traces_tags` | string[] | Следы |
| `additives_tags` | string[] | Добавки (`en:e322` и т.п.) |
| `nutrition_grades` | string | Nutri-Score `a–e` |
| `nutriscore_score` | int | Числовой score Nutri-Score |
| `nova_group` | int | Группа NOVA 1–4 |
| `nutriments` | object | Пищевая ценность на 100 г |

Поля `nutriments`:

| Поле | Описание |
|---|---|
| `energy-kcal_100g` | ккал/100 г |
| `proteins_100g` | белки, г/100 г |
| `fat_100g` | жиры, г/100 г |
| `saturated-fat_100g` | насыщ. жиры, г/100 г |
| `carbohydrates_100g` | углеводы, г/100 г |
| `sugars_100g` | сахара, г/100 г |
| `salt_100g` | соль, г/100 г |
| `fiber_100g` | клетчатка, г/100 г |

### Коды ошибок

| HTTP | Причина | Поведение nutricli |
|---|---|---|
| `200` | OK | Вывод данных |
| `404` | Продукт не найден | `ApiError` → exit 1 (в `compare` — предупреждение) |
| `429` | Превышен лимит | Retry, затем `ApiError` → exit 1 |
| `5xx` | Ошибка сервера | Retry, затем `ApiError` → exit 1 |

---

## 2. Legacy-поиск

```
GET /cgi/search.pl
```

Используется командой `search`.

### Query-параметры

| Параметр | Тип | Обязательный | Описание |
|---|---|---|---|
| `search_terms` | string | да | Поисковый запрос |
| `search_simple` | int | нет | `1` — простой поиск |
| `action` | string | нет | `process` |
| `json` | int | нет | `1` — вернуть JSON |
| `page` | int | нет | Номер страницы (≥ 1) |
| `page_size` | int | нет | Размер страницы (1–100) |

### Пример curl

```bash
curl -s \
  -H "User-Agent: nutricli/0.1.0 (mikemaus2002@gmail.com)" \
  "https://world.openfoodfacts.org/cgi/search.pl?search_terms=oat%20milk&search_simple=1&action=process&json=1&page=1&page_size=20"
```

### Поля ответа

| Поле | Тип | Описание |
|---|---|---|
| `count` | int | Всего найдено |
| `page` | int | Текущая страница |
| `page_size` | int | Размер страницы |
| `products` | object[] | Список продуктов (поля как в п. 1) |

### Коды ошибок

| HTTP | Причина | Поведение nutricli |
|---|---|---|
| `200` | OK | Вывод таблицы или JSON |
| `400` | Некорректные параметры | `ApiError` → exit 1 |
| `429` | Превышен лимит | Retry, затем `ApiError` → exit 1 |
| `5xx` | Ошибка сервера | Retry, затем `ApiError` → exit 1 |

---

## 3. Поиск по оценке Nutri-Score (v2)

```
GET /api/v2/search
```

Используется командой `search-by-grade`.

### Query-параметры

| Параметр | Тип | Обязательный | Описание |
|---|---|---|---|
| `nutrition_grades_tags` | string | да | Оценка `a–e` |
| `page` | int | нет | Номер страницы (≥ 1) |
| `page_size` | int | нет | Размер страницы (1–100) |
| `fields` | string | нет | Список полей через запятую |

### Пример curl

```bash
curl -s \
  -H "User-Agent: nutricli/0.1.0 (mikemaus2002@gmail.com)" \
  "https://world.openfoodfacts.org/api/v2/search?nutrition_grades_tags=a&page=1&page_size=20"
```

### Поля ответа

| Поле | Тип | Описание |
|---|---|---|
| `count` | int | Всего найдено |
| `page` | int | Текущая страница |
| `page_size` | int | Размер страницы |
| `products` | object[] | Список продуктов (поля как в п. 1) |

### Коды ошибок

| HTTP | Причина | Поведение nutricli |
|---|---|---|
| `200` | OK | Вывод таблицы или JSON |
| `400` | Некорректная оценка | `InvalidInputError` → exit 2 (до запроса) |
| `429` | Превышен лимит | Retry, затем `ApiError` → exit 1 |
| `5xx` | Ошибка сервера | Retry, затем `ApiError` → exit 1 |

---

## Лимиты

| Тип запроса | Лимит |
|---|---|
| Product | 15 запросов/мин на IP |
| Search | 10 запросов/мин на IP |

При превышении API возвращает `429 Too Many Requests`. Клиент делает
`NUTRICLI_MAX_RETRIES` попыток с экспоненциальной задержкой.

`nutricli compare` дополнительно выдерживает паузу **1 секунда** между
запросами двух продуктов.

---

## Соответствие команд и endpoints

| Команда | Endpoint |
|---|---|
| `product BARCODE` | `GET /api/v2/product/{barcode}` |
| `analyze BARCODE` | `GET /api/v2/product/{barcode}` |
| `nutriscore BARCODE` | `GET /api/v2/product/{barcode}` |
| `compare BARCODE1 BARCODE2` | `GET /api/v2/product/{barcode}` ×2 |
| `search QUERY` | `GET /cgi/search.pl` |
| `search-by-grade GRADE` | `GET /api/v2/search` |
| `config show` | — (локально) |

---

## Коды возврата CLI

| Код | Значение |
|---|---|
| `0` | Успех |
| `1` | Ошибка API: 404, 429, 5xx, сеть, таймаут, битый JSON |
| `2` | Неверный ввод: битый barcode, grade, конфликт опций, `--page 0` |

---

## Примечания

- Open Food Facts — краудсорсинговый проект: данные могут быть неполными или устаревшими.
- `nutricli` не даёт медицинских или диетологических рекомендаций.
- Официальная документация API: <https://openfoodfacts.github.io/openfoodfacts-server/api/>.
```