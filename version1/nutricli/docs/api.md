# docs/api.md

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