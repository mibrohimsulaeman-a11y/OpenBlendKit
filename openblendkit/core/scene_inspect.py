"""Read-only Blender scene inspection helpers."""

from __future__ import annotations

from typing import Any

from .blender_runtime import require_bpy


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
    return [name for name in collection_names if name]


def _object_info(obj: Any) -> dict[str, Any]:
    data = getattr(obj, "data", None)
    return {
        "name": _name(obj),
        "type": str(getattr(obj, "type", "")),
        "data_name": _name(data),
        "location": _vector(getattr(obj, "location", [])),
        "rotation_euler": _vector(getattr(obj, "rotation_euler", [])),
        "scale": _vector(getattr(obj, "scale", [])),
        "dimensions": _vector(getattr(obj, "dimensions", [])),
        "matrix_world": _matrix_flat(getattr(obj, "matrix_world", [])),
        "materials": _object_material_names(obj),
        "modifiers": [_modifier_info(modifier) for modifier in getattr(obj, "modifiers", [])],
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


def _blank_result(collection_name: str | None) -> dict[str, Any]:
    return {
        "ok": False,
        "read_only": True,
        "blender_available": False,
        "collection_filter": collection_name,
        "scene": None,
        "collections": [],
        "objects": [],
        "object_names": [],
        "materials": [],
        "cameras": [],
        "lights": [],
        "counts": {
            "collections": 0,
            "objects": 0,
            "materials": 0,
            "cameras": 0,
            "lights": 0,
        },
        "errors": [],
    }


def _objects_for_collection(collection: Any) -> list[Any]:
    return sorted(list(collection.objects), key=lambda obj: obj.name)


def inspect_scene(*, collection_name: str | None = None) -> dict[str, Any]:
    """Return a JSON-safe, read-only summary of the active Blender scene.

    The function intentionally uses Blender data-block reads only. It does not
    call operators, modify selection, mutate context, create data, or persist
    artifacts.
    """

    result = _blank_result(collection_name)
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
        collections = [collection]
        objects = _objects_for_collection(collection)
    else:
        collections = sorted(list(bpy.data.collections), key=lambda item: item.name)
        objects = sorted(list(bpy.data.objects), key=lambda item: item.name)

    object_names = {obj.name for obj in objects}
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

    result.update(
        {
            "ok": True,
            "scene": _scene_info(bpy),
            "collections": [_collection_info(collection) for collection in collections],
            "objects": [_object_info(obj) for obj in objects],
            "materials": [_material_info(material) for material in materials],
            "cameras": [_camera_info(camera) for camera in cameras],
            "lights": [_light_info(light) for light in lights],
            "counts": {
                "collections": len(collections),
                "objects": len(objects),
                "materials": len(materials),
                "cameras": len(cameras),
                "lights": len(lights),
            },
            "object_names": sorted(object_names),
        }
    )
    return result
