from __future__ import annotations

from typing import Annotated, Any

from pydantic import (
    AliasChoices,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
)


def _coerce_float(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _coerce_int(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _coerce_str_list(value: Any) -> list[str] | None:
    if value is None:
        return None
    if isinstance(value, list):
        return [str(item) for item in value]
    return [str(value)]


OptionalFloat = Annotated[float | None, BeforeValidator(_coerce_float)]
OptionalInt = Annotated[int | None, BeforeValidator(_coerce_int)]
OptionalTagList = Annotated[list[str] | None, BeforeValidator(_coerce_str_list)]


class Nutriments(BaseModel):
    """Пищевая ценность на 100 g. Все поля — Optional."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    energy_kcal: OptionalFloat = Field(default=None, alias="energy-kcal_100g")
    energy_kj: OptionalFloat = Field(default=None, alias="energy-kj_100g")
    fat: OptionalFloat = Field(default=None, alias="fat_100g")
    saturated_fat: OptionalFloat = Field(default=None, alias="saturated-fat_100g")
    carbohydrates: OptionalFloat = Field(default=None, alias="carbohydrates_100g")
    sugars: OptionalFloat = Field(default=None, alias="sugars_100g")
    fiber: OptionalFloat = Field(default=None, alias="fiber_100g")
    proteins: OptionalFloat = Field(default=None, alias="proteins_100g")
    salt: OptionalFloat = Field(default=None, alias="salt_100g")
    sodium: OptionalFloat = Field(default=None, alias="sodium_100g")


class Product(BaseModel):
    """Карточка продукта Open Food Facts. Все поля — Optional."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    code: str | None = None
    product_name: str | None = None
    brands: str | None = None
    quantity: str | None = None
    serving_size: str | None = None

    nutrition_grades: str | None = Field(
        default=None,
        validation_alias=AliasChoices("nutrition_grades", "nutriscore_grade"),
    )
    nutriscore_score: OptionalInt = None
    nova_group: OptionalInt = None
    ecoscore_grade: str | None = None

    ingredients_text: str | None = None
    allergens_tags: OptionalTagList = None
    traces_tags: OptionalTagList = None
    additives_tags: OptionalTagList = None
    labels_tags: OptionalTagList = None
    categories_tags: OptionalTagList = None
    countries_tags: OptionalTagList = None
    stores_tags: OptionalTagList = None

    image_url: str | None = None

    nutriments: Nutriments | None = None
    nutriscore_data: dict[str, Any] | None = None


class SearchResponse(BaseModel):
    """Ответ поисковых эндпоинтов OFF. Все поля — Optional."""

    model_config = ConfigDict(extra="ignore")

    count: OptionalInt = None
    page: OptionalInt = None
    page_size: OptionalInt = None
    page_count: OptionalInt = None
    products: list[Product] | None = None