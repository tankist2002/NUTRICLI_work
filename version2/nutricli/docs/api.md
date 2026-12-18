# API-справочник nutricli

Какие запросы отправляет `nutricli.api.ApiClient`, какие параметры и поля
ожидает, как обрабатывает ошибки.

Общие сведения:

- базовый URL — из `NUTRICLI_BASE_URL` (по умолчанию
  `https://world.openfoodfacts.org`);
- каждый запрос сопровождается User-Agent вида
  `nutricli/0.1.0 (<contact_email>)` — требование OFF;
- транспорт — httpx (async), редиректы следуются автоматически.

---

## GET /api/v2/product/{code}.json

Карточка продукта по штрих-коду.

### Параметры

| Параметр | Тип | Значение |
|---|---|---|
| `{code}` | путь | EAN-13/EAN-8/UPC: 8, 12, 13 или 14 цифр |
| `fields` | query | `code,product_name,brands,categories,quantity,nutriscore_grade,nutriscore_score,nova_group,nutriments,ingredients_text,image_front_small_url,allergens,allergens_tags,additives_tags` |

Клиент проверяет код до отправки: нецифровые или неподходящей длины —
ошибка без запроса.

### Пример curl

```bash
curl "https://world.openfoodfacts.org/api/v2/product/3017620422003.json?fields=code,product_name,brands,nutriscore_grade,nutriments"
```

### Поля ответа

Конверт:

| Поле | Тип | Описание |
|---|---|---|
| `status` | int | `1` — найден, `0` — не найден |
| `product` | object | Карточка продукта (отсутствует при `status: 0`) |

Карточка (`product`):

| Поле | Тип | Описание |
|---|---|---|
| `code` | str | Штрих-код |
| `product_name` | str | Название |
| `brands` | str \| null | Бренды через запятую |
| `categories` | str \| null | Категории |
| `quantity` | str \| null | Фасовка («500 g») |
| `nutriscore_grade` | str \| null | `a`–`e` (иногда `unknown`) |
| `nutriscore_score` | float \| null | Числовой балл Nutri-Score |
| `nova_group` | int \| null | 1–4 |
| `nutriments` | object | Пищевая ценность (см. ниже) |
| `ingredients_text` | str \| null | Состав |
| `image_front_small_url` | str \| null | Фото фасада |
| `allergens`, `allergens_tags` | str / list | Аллергены |
| `additives_tags` | list | Добавки (E-индексы) |

Вложение `nutriments` (значения на 100 г; ключи могут отсутствовать):

| Поле | Тип |
|---|---|
| `energy-kcal_100g` | float \| null |
| `fat_100g` | float \| null |
| `saturated-fat_100g` | float \| null |
| `carbohydrates_100g` | float \| null |
| `sugars_100g` | float \| null |
| `proteins_100g` | float \| null |
| `salt_100g` | float \| null |
| `fiber_100g` | float \| null |

### Пример ответа (сокращённо)

```json
{
  "status": 1,
  "product": {
    "code": "3017620422003",
    "product_name": "Nutella",
    "brands": "Ferrero",
    "nutriscore_grade": "e",
    "nutriments": {
      "energy-kcal_100g": 539,
      "fat_100g": 30.9,
      "sugars_100g": 56.3
    }
  }
}
```

Клиент также принимает «голый» объект продукта без конверта (так
отвечают некоторые обёртки) — считаем его найденным.

---

## GET /api/v2/search

Основной поиск v2.

### Параметры

| Параметр | Тип | Описание |
|---|---|---|
| `search_terms` | str | Текст запроса (если задан) |
| `categories_tags` | str | Категории через запятую (`en:breakfast-cereals`) |
| `nutrition_grades_tags` | str | Оценки через запятую (`a,b`) |
| `sort_by` | str | Сортировка (например `product_name`) |
| `fields` | str | `code,product_name,brands,nutriscore_grade` |
| `page` | int | Номер страницы, ≥ 1 |
| `page_size` | int | Строк на странице, 1–100 |

`page_size` вне диапазона 1–100 — ошибка на стороне клиента.

### Пример curl

```bash
curl "https://world.openfoodfacts.org/api/v2/search?nutrition_grades_tags=a&categories_tags=en:breakfast-cereals&page_size=5&fields=code,product_name,brands,nutriscore_grade"
```

### Поля ответа

| Поле | Тип | Описание |
|---|---|---|
| `count` | int | Всего найдено |
| `page` | int | Текущая страница |
| `page_size` | int | Размер страницы |
| `products` | list | Массив `SearchHit`: `code`, `product_name`, `brands`, `nutriscore_grade` |

### Пример ответа (сокращённо)

```json
{
  "count": 42,
  "page": 1,
  "page_size": 5,
  "products": [
    {"code": "0000000000000", "product_name": "Example cereal",
     "brands": "Example", "nutriscore_grade": "a"}
  ]
}
```

---

## GET /cgi/search.pl?json=1

Legacy-поиск, используется командой `search`. Параметры те же, что у
v2-поиска (без оценок), плюс обязательный `json=1`.

### Пример curl

```bash
curl "https://world.openfoodfacts.org/cgi/search.pl?search_terms=cola&page_size=5&page=1&json=1&fields=code,product_name,brands,nutriscore_grade"
```

Формат ответа — как у `/api/v2/search`.

---

## Коды ошибок и поведение клиента

| Условие | Поведение клиента | Код выхода CLI |
|---|---|---|
| `200` + `status: 0` / пусто | `ProductNotFound` | 1 |
| HTTP 404 | `ProductNotFound` сразу, без ретраев | 1 |
| HTTP 429 | Ретраи по `Retry-After` (≤ 5 с); после исчерпания — `RateLimitError` | 1 |
| HTTP 5xx | Ретраи, задержка `1.5^n`; после исчерпания — `ApiError` | 1 |
| Таймаут / сетевая ошибка | Ретраи с задержкой `1.5^n`; после исчерпания — `ApiError` | 1 |
| Невалидный JSON | `ApiError` сразу | 1 |
| Неожиданная схема ответа | `ApiError` с числом ошибок валидации | 1 |
| Неверный штрих-код / `page_size` | Ошибка до отправки запроса | 2 |

Паузы между запросами: 1 с для продукта, 3 с для поиска (лимитеры на
клиенте, не зависят от сети).

Полная формулировка ошибок CLI — в корневом `README.md`, раздел
«Обработка ошибок и коды выхода».
