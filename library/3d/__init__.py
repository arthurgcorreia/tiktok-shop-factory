"""Biblioteca de Componentes 3D paramétricos do tiktok-shop-factory."""
from .api import (
    REGISTRY_PATH,
    SCHEMA_PATH,
    VALID_CATEGORIES,
    build_in_blender,
    compose_spec,
    get_component,
    is_banned_identifier,
    list_components,
    load_component_callable,
    load_registry,
    register_usage,
    resolve_params,
    save_registry,
)

__all__ = [
    "REGISTRY_PATH",
    "SCHEMA_PATH",
    "VALID_CATEGORIES",
    "build_in_blender",
    "compose_spec",
    "get_component",
    "is_banned_identifier",
    "list_components",
    "load_component_callable",
    "load_registry",
    "register_usage",
    "resolve_params",
    "save_registry",
]
