"""Recipe registry for reusable OpenBlendKit workflows."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


RecipeHandler = Callable[..., Any]
RECIPE_ID_RE = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)*\.v[0-9]+$")


@dataclass(frozen=True, slots=True)
class Recipe:
    """A reusable workflow callable by Python, Blender operators, or MCP."""

    recipe_id: str
    title: str
    description: str
    handler: RecipeHandler
    tags: tuple[str, ...] = ()

    def summary(self) -> dict[str, Any]:
        return {
            "recipe_id": self.recipe_id,
            "title": self.title,
            "description": self.description,
            "tags": list(self.tags),
        }


class RecipeRegistry:
    """In-memory recipe registry."""

    def __init__(self) -> None:
        self._recipes: dict[str, Recipe] = {}

    def register(self, recipe: Recipe) -> None:
        if not RECIPE_ID_RE.fullmatch(recipe.recipe_id):
            raise ValueError(f"Invalid recipe id: {recipe.recipe_id}")
        if recipe.recipe_id in self._recipes:
            raise ValueError(f"Recipe already registered: {recipe.recipe_id}")
        self._recipes[recipe.recipe_id] = recipe

    def get(self, recipe_id: str) -> Recipe:
        try:
            return self._recipes[recipe_id]
        except KeyError as exc:
            raise KeyError(f"Unknown recipe: {recipe_id}") from exc

    def list_ids(self) -> list[str]:
        return sorted(self._recipes)

    def list_summaries(self) -> list[dict[str, Any]]:
        return [self._recipes[recipe_id].summary() for recipe_id in self.list_ids()]

    def apply(self, recipe_id: str, **kwargs: Any) -> Any:
        recipe = self.get(recipe_id)
        return recipe.handler(**kwargs)
