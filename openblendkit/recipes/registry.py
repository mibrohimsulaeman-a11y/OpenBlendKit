"""Recipe registry for reusable OpenBlendKit workflows."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from openblendkit.core.safety import SafetyPolicy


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
    input_schema: dict[str, Any] = field(default_factory=dict)
    mutation_kind: str = "unspecified"
    rollback_strategies: tuple[str, ...] = ()
    requires_blender: bool = True

    def summary(self) -> dict[str, Any]:
        return {
            "recipe_id": self.recipe_id,
            "title": self.title,
            "description": self.description,
            "tags": list(self.tags),
            "input_schema": self.input_schema,
            "mutation_kind": self.mutation_kind,
            "rollback_strategies": list(self.rollback_strategies),
            "requires_blender": self.requires_blender,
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

    def apply(
        self,
        recipe_id: str,
        *,
        policy: SafetyPolicy | None = None,
        **kwargs: Any,
    ) -> Any:
        if policy is not None:
            policy.assert_recipe_allowed(recipe_id)
        recipe = self.get(recipe_id)
        return recipe.handler(**kwargs)
