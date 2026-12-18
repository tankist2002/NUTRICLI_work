"""Pydantic-модели ответов OFF."""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class Nutriments(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    energy_kcal_100g: float | None = Field(default=None, alias="energy-kcal_100g")
    fat_100g: float | None = None
    saturated_fat_100g: float | None = Field(default=None, alias="saturated-fat_100g")
    carbohydrates_100g: float | None = None
    sugars_100g: float | None = None
    proteins_100g: float | None = None
    salt_100g: float | None = None
    fiber_100g: float | None = None


class Product(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    code: str = ""
    product_name: str = ""
    brands: str | None = None
    categories: str | None = None
    quantity: str | None = None
    nutriscore_grade: str | None = None
    nutriscore_score: float | None = None
    nova_group: int | None = None
    nutriments: Nutriments = Field(default_factory=Nutriments)
    ingredients_text: str | None = None
    image_front_small_url: str | None = None
    allergens: str | None = None
    allergens_tags: list[str] = Field(default_factory=list)
    additives_tags: list[str] = Field(default_factory=list)


class SearchHit(BaseModel):
    code: str = ""
    product_name: str = ""
    brands: str | None = None
    nutriscore_grade: str | None = None


class SearchResponse(BaseModel):
    count: int = 0
    page: int = 1
    page_size: int = 20
    products: list[SearchHit] = Field(default_factory=list)
