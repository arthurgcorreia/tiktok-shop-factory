"""Atalho importável para a Biblioteca de Componentes 3D (library/3d/api.py).

Como '3d' começa com dígito em Python, importe este módulo nas cenas e ferramentas:
    from tsf.library3d import list_components, resolve_params, compose_spec, build_in_blender
"""
from __future__ import annotations

import importlib.util
import os

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_API_PATH = os.path.join(_REPO, "library", "3d", "api.py")
_SPEC = importlib.util.spec_from_file_location("tsf_library_3d_api", _API_PATH)
assert _SPEC is not None and _SPEC.loader is not None
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)

REGISTRY_PATH = _MOD.REGISTRY_PATH
SCHEMA_PATH = _MOD.SCHEMA_PATH
VALID_CATEGORIES = _MOD.VALID_CATEGORIES
is_banned_identifier = _MOD.is_banned_identifier
load_registry = _MOD.load_registry
save_registry = _MOD.save_registry
list_components = _MOD.list_components
get_component = _MOD.get_component
resolve_params = _MOD.resolve_params
compose_spec = _MOD.compose_spec
load_component_callable = _MOD.load_component_callable
build_in_blender = _MOD.build_in_blender
register_usage = _MOD.register_usage

__all__ = [
    "REGISTRY_PATH",
    "SCHEMA_PATH",
    "VALID_CATEGORIES",
    "is_banned_identifier",
    "load_registry",
    "save_registry",
    "list_components",
    "get_component",
    "resolve_params",
    "compose_spec",
    "load_component_callable",
    "build_in_blender",
    "register_usage",
]
