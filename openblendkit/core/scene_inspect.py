"""Read-only Blender scene inspection helpers."""

from __future__ import annotations

from typing import Any

from .blender_runtime import require_bpy


DEFAULT_MAX_OBJECTS = 512
DEFAULT_MAX_COLLECTIONS = 128


def _name(data_block: Any | None) -> str | None:
    if data_block is None:
        return None
    name = getattr(data_block, "name", None)
    return str(name) if name is not None else None


def _float_or_none(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return round(float(value), 6)
    except (TypeError, ValueError):
        return None


def _int_or_none(value: Any) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _positive_limit(name: str, value: int) -> int:
    try:
        resolved = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be an integer.") from exc
    if resolved <= 0:
        raise ValueError(f"{name} must be positive.")
    return resolved


def _vector(value: Any) -> list[float]:
    try:
        return [round(float(item), 6) for item in value]
    except (TypeError, ValueError):
        return []


def _matrix_flat(value: Any) -> list[float]:
    try:
        return [round(float(item), 6) for row in value for item in row]
    except (TypeError, ValueError):
        return []


def _material_info(material: Any) -> dict[str, Any]:
    return {
        "name": _name(material),
        "users": _int_or_none(getattr(material, "users", None)),
        "diffuse_color": _vector(getattr(material, "diffuse_color", [])),
        "use_nodes": bool(getattr(material, "use_nodes", False)),
    }


def _modifier_info(modifier: Any) -> dict[str, Any]:
    return {
        "name": _name(modifier),
        "type": str(getattr(modifier, "type", "")),
        "show_viewport": bool(getattr(modifier, "show_viewport", False)),
        "show_render": bool(getattr(modifier, "show_render", False)),
    }


def _object_material_names(obj: Any) -> list[str]:
    data = getattr(obj, "data", None)
    materials = getattr(data, "materials", []) if data is not None else []
    return [name for name in (_name(material) for material in materials) if name is not None]


def _object_collection_names(obj: Any) -> list[str]:
    collection_names = (_name(collection) for collection in getattr(obj, "users_collection", []))
    return sorted(name for name in collection_names if name)


def _object_info(
    obj: Any,
    *,
    include_materials: bool,
    include_modifiers: bool,
) -> dict[str, Any]:
    data = getattr(obj, "data", None)
    modifiers = []
    if include_modifiers:
        modifiers = [_modifier_info(modifier) for modifier in getattr(obj, "modifiers", [])]
    return {
        "name": _name(obj),
        "type": str(getattr(obj, "type", "")),
        "data_name": _name(data),
        "location": _vector(getattr(obj, "location", [])),
        "rotation_euler": _vector(getattr(obj, "rotation_euler", [])),
        "scale": _vector(getattr(obj, "scale", [])),
        "dimensions": _vector(getattr(obj, "dimensions", [])),
        "matrix_world": _matrix_flat(getattr(obj, "matrix_world", [])),
        "materials": _object_material_names(obj) if include_materials else [],
        "modifiers": modifiers,
        "collections": _object_collection_names(obj),
        "hide_viewport": bool(getattr(obj, "hide_viewport", False)),
        "hide_render": bool(getattr(obj, "hide_render", False)),
    }


def _collection_info(collection: Any) -> dict[str, Any]:
    return {
        "name": _name(collection),
        "object_names": sorted(obj.name for obj in getattr(collection, "objects", [])),
        "child_names": sorted(child.name for child in getattr(collection, "children", [])),
        "hide_viewport": bool(getattr(collection, "hide_viewport", False)),
        "hide_render": bool(getattr(collection, "hide_render", False)),
    }


def _camera_info(camera: Any) -> dict[str, Any]:
    data = getattr(camera, "data", None)
    return {
        "name": _name(camera),
        "data_name": _name(data),
        "location": _vector(getattr(camera, "location", [])),
        "rotation_euler": _vector(getattr(camera, "rotation_euler", [])),
        "lens": _float_or_none(getattr(data, "lens", None)),
        "type": str(getattr(data, "type", "")) if data is not None else None,
    }


def _light_info(light: Any) -> dict[str, Any]:
    data = getattr(light, "data", None)
    return {
        "name": _name(light),
        "data_name": _name(data),
        "location": _vector(getattr(light, "location", [])),
        "type": str(getattr(data, "type", "")) if data is not None else None,
        "energy": _float_or_none(getattr(data, "energy", None)),
        "size": _float_or_none(getattr(data, "size", None)),
    }


def _scene_info(bpy: Any) -> dict[str, Any]:
    scene = bpy.context.scene
    camera = getattr(scene, "camera", None)
    return {
        "name": _name(scene),
        "frame_current": _int_or_none(getattr(scene, "frame_current", None)),
        "camera": _name(camera),
        "render_engine": str(getattr(scene.render, "engine", "")),
        "unit_system": str(getattr(scene.unit_settings, "system", "")),
    }


def _blank_counts() -> dict[str, int]:
    return {
        "collections": 0,
        "objects": 0,
        "materials": 0,
        "cameras": 0,
        "lights": 0,
        "total_collections": 0,
        "total_objects": 0,
        "total_materials": 0,
        "total_cameras": 0,
        "total_lights": 0,
    }


def _blank_result(
    collection_name: str | None,
    *,
    max_objects: int,
    max_collections: int,
    include_materials: bool,
    include_modifiers: bool,
) -> dict[str, Any]:
    return {
        "ok": False,
        "read_only": True,
        "blender_available": False,
        "collection_filter": collection_name,
        "limits": {
            "max_objects": max_objects,
            "max_collections": max_collections,
            "include_materials": include_materials,
            "include_modifiers": include_modifiers,
        },
        "truncated": False,
        "scene": None,
        "collections": [],
        "objects": [],
        "object_names": [],
        "materials": [],
        "cameras": [],
        "lights": [],
        "counts": _blank_counts(),
        "errors": [],
    }


def _objects_for_collection(collection: Any) -> list[Any]:
    return sorted(list(collection.objects), key=lambda obj: obj.name)


def _truncate(items: list[Any], maximum: int) -> tuple[list[Any], bool]:
    return items[:maximum], len(items) > maximum


def inspect_scene(
    *,
    collection_name: str | None = None,
    max_objects: int = DEFAULT_MAX_OBJECTS,
    max_collections: int = DEFAULT_MAX_COLLECTIONS,
    include_materials: bool = True,
    include_modifiers: bool = True,
) -> dict[str, Any]:
    """Return a JSON-safe, read-only summary of the active Blender scene.

    The function intentionally uses Blender data-block reads only. It does not
    call operators, modify selection, mutate context, create data, or persist
    artifacts.
    """

    resolved_max_objects = _positive_limit("max_objects", max_objects)
    resolved_max_collections = _positive_limit("max_collections", max_collections)
    result = _blank_result(
        collection_name,
        max_objects=resolved_max_objects,
        max_collections=resolved_max_collections,
        include_materials=bool(include_materials),
        include_modifiers=bool(include_modifiers),
    )
    try:
        bpy = require_bpy()
    except RuntimeError as exc:
        result["errors"].append(str(exc))
        return result

    result["blender_available"] = True

    if collection_name:
        collection = bpy.data.collections.get(collection_name)
        if collection is None:
            result["scene"] = _scene_info(bpy)
            result["errors"].append(f"Collection not found: {collection_name}")
            return result
        all_collections = [collection]
        all_objects = _objects_for_collection(collection)
    else:
        all_collections = sorted(list(bpy.data.collections), key=lambda item: item.name)
        all_objects = sorted(list(bpy.data.objects), key=lambda item: item.name)

    collections, collections_truncated = _truncate(all_collections, resolved_max_collections)
    objects, objects_truncated = _truncate(all_objects, resolved_max_objects)
    object_names = {obj.name for obj in objects}
    materials = []
    if include_materials:
        materials = sorted(
            {
                material.name: material
                for obj in objects
                for material in getattr(getattr(obj, "data", None), "materials", [])
                if material is not None
            }.values(),
            key=lambda item: item.name,
        )
    cameras = [obj for obj in objects if getattr(obj, "type", "") == "CAMERA"]
    lights = [obj for obj in objects if getattr(obj, "type", "") == "LIGHT"]

    all_materials = []
    if include_materials:
        all_materials = sorted(
            {
                material.name: material
                for obj in all_objects
                for material in getattr(getattr(obj, "data", None), "materials", [])
                if material is not None
            }.values(),
            key=lambda item: item.name,
        )
    all_cameras = [obj for obj in all_objects if getattr(obj, "type", "") == "CAMERA"]
    all_lights = [obj for obj in all_objects if getattr(obj, "type", "") == "LIGHT"]

    result.update(
        {
            "ok": True,
            "scene": _scene_info(bpy),
            "collections": [_collection_info(collection) for collection in collections],
            "objects": [
                _object_info(
                    obj,
                    include_materials=bool(include_materials),
                    include_modifiers=bool(include_modifiers),
                )
                for obj in objects
            ],
            "materials": [_material_info(material) for material in materials],
            "cameras": [_camera_info(camera) for camera in cameras],
            "lights": [_light_info(light) for light in lights],
            "counts": {
                "collections": len(collections),
                "objects": len(objects),
                "materials": len(materials),
                "cameras": len(cameras),
                "lights": len(lights),
                "total_collections": len(all_collections),
                "total_objects": len(all_objects),
                "total_materials": len(all_materials),
                "total_cameras": len(all_cameras),
                "total_lights": len(all_lights),
            },
            "object_names": sorted(object_names),
            "truncated": collections_truncated or objects_truncated,
        }
    )
    return result
