"""Guarded Blender runtime helpers for native OpenBlendKit recipes.

This module is importable outside Blender. Functions that require Blender call
``require_bpy()`` at execution time and fail with an explicit runtime error when
Blender's Python module is unavailable.
"""

from __future__ import annotations

import math
from typing import Any, Sequence

Color = tuple[float, float, float, float]
Vector3 = tuple[float, float, float]


def require_bpy() -> Any:
    """Return Blender's ``bpy`` module or raise a clear runtime error."""

    try:  # pragma: no cover - only available inside Blender
        import bpy  # type: ignore[import-not-found]
    except Exception as exc:  # pragma: no cover - exercised outside Blender
        raise RuntimeError("Blender Python module is required for this operation.") from exc
    return bpy


def get_blender_version() -> str:
    bpy = require_bpy()
    return getattr(bpy.app, "version_string", str(getattr(bpy.app, "version", "unknown")))


def _remove_collection_objects(bpy: Any, collection: Any) -> None:
    for child in list(collection.children):
        _remove_collection_objects(bpy, child)
        bpy.data.collections.remove(child)
    for obj in list(collection.objects):
        bpy.data.objects.remove(obj, do_unlink=True)


def delete_collection_with_objects(name: str) -> bool:
    """Delete a collection and all nested objects/collections if it exists."""

    bpy = require_bpy()
    existing = bpy.data.collections.get(name)
    if existing is None:
        return False
    _remove_collection_objects(bpy, existing)
    bpy.data.collections.remove(existing)
    return True


def create_or_replace_collection(name: str) -> Any:
    """Create an empty scene-linked collection, replacing an existing one."""

    bpy = require_bpy()
    delete_collection_with_objects(name)

    collection = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(collection)
    return collection


def make_material(name: str, color: Color) -> Any:
    """Create or update a basic material."""

    bpy = require_bpy()
    material = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    material.diffuse_color = color
    return material


def link_object_to_collection(obj: Any, collection: Any) -> Any:
    """Link an object only to the target collection to reduce scene clutter."""

    if obj.name not in collection.objects:
        collection.objects.link(obj)
    for user_collection in list(obj.users_collection):
        if user_collection != collection:
            user_collection.objects.unlink(obj)
    return obj


def add_bevel_modifier(obj: Any, amount: float, segments: int = 1) -> Any:
    """Add a standard bevel modifier to an object."""

    modifier = obj.modifiers.new(name="OBK_bevel", type="BEVEL")
    modifier.width = amount
    modifier.segments = segments
    return modifier


def add_weighted_normal_modifier(obj: Any) -> Any:
    """Add a standard weighted-normal modifier to an object."""

    modifier = obj.modifiers.new(name="OBK_weighted_normal", type="WEIGHTED_NORMAL")
    if hasattr(modifier, "keep_sharp"):
        modifier.keep_sharp = True
    return modifier


def _assign_material(obj: Any, material: Any | None) -> None:
    if material is not None:
        obj.data.materials.append(material)


def create_cube_object(
    name: str,
    *,
    dimensions: Vector3,
    location: Vector3,
    collection: Any,
    material: Any | None = None,
) -> Any:
    """Create a deterministic cube mesh via Blender data API."""

    bpy = require_bpy()
    x, y, z = dimensions
    hx, hy, hz = x / 2, y / 2, z / 2
    vertices = [
        (-hx, -hy, -hz),
        (hx, -hy, -hz),
        (hx, hy, -hz),
        (-hx, hy, -hz),
        (-hx, -hy, hz),
        (hx, -hy, hz),
        (hx, hy, hz),
        (-hx, hy, hz),
    ]
    faces = [
        (0, 1, 2, 3),
        (4, 7, 6, 5),
        (0, 4, 5, 1),
        (1, 5, 6, 2),
        (2, 6, 7, 3),
        (3, 7, 4, 0),
    ]
    mesh = bpy.data.meshes.new(f"{name}_mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    _assign_material(obj, material)
    return link_object_to_collection(obj, collection)


def _circle_vertex(axis: str, radius: float, offset: float, angle: float) -> Vector3:
    if axis == "Y":
        return (math.cos(angle) * radius, offset, math.sin(angle) * radius)
    if axis == "X":
        return (offset, math.cos(angle) * radius, math.sin(angle) * radius)
    return (math.cos(angle) * radius, math.sin(angle) * radius, offset)


def create_cylinder_object(
    name: str,
    *,
    radius: float,
    depth: float,
    location: Vector3,
    collection: Any,
    material: Any | None = None,
    vertices: int = 24,
    axis: str = "Z",
) -> Any:
    """Create a deterministic cylinder mesh via Blender data API."""

    if vertices < 3:
        raise ValueError("Cylinder requires at least three vertices.")
    if axis not in {"X", "Y", "Z"}:
        raise ValueError("axis must be one of 'X', 'Y', or 'Z'.")

    bpy = require_bpy()
    half_depth = depth / 2
    bottom: list[Vector3] = []
    top: list[Vector3] = []
    for index in range(vertices):
        angle = (index / vertices) * math.tau
        bottom.append(_circle_vertex(axis, radius, -half_depth, angle))
        top.append(_circle_vertex(axis, radius, half_depth, angle))

    mesh_vertices: list[Vector3] = bottom + top
    bottom_center = len(mesh_vertices)
    top_center = bottom_center + 1
    mesh_vertices.extend(
        [
            _circle_vertex(axis, 0.0, -half_depth, 0.0),
            _circle_vertex(axis, 0.0, half_depth, 0.0),
        ]
    )

    faces: list[Sequence[int]] = []
    for index in range(vertices):
        next_index = (index + 1) % vertices
        faces.append((index, next_index, vertices + next_index, vertices + index))
        faces.append((bottom_center, next_index, index))
        faces.append((top_center, vertices + index, vertices + next_index))

    mesh = bpy.data.meshes.new(f"{name}_mesh")
    mesh.from_pydata(mesh_vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    _assign_material(obj, material)
    return link_object_to_collection(obj, collection)
