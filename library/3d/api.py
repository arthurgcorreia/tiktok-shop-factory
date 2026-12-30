"""API da Biblioteca de Componentes 3D paramétricos (library/3d).

Funciona fora do Blender (para listar, filtrar, validar, resolver variantes e
montar planos de composição) e dentro do Blender (bpy) para instanciar o
componente diretamente a partir do módulo e entrypoint registrados.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
from copy import deepcopy
from typing import Any

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(HERE))
REGISTRY_PATH = os.path.join(HERE, "registry.json")
SCHEMA_PATH = os.path.join(HERE, "registry.schema.json")

VALID_CATEGORIES = (
    "characters",
    "hair",
    "beards",
    "eyebrows",
    "clothes",
    "accessories",
    "props",
    "sets",
    "materials",
    "expressions",
    "animations",
)

_VALIDATOR_MOD = None


def _get_validator():
    global _VALIDATOR_MOD
    if _VALIDATOR_MOD is None:
        vpath = os.path.join(REPO_ROOT, "tools", "validate-3d-library.py")
        spec = importlib.util.spec_from_file_location("tsf_validate_3d_library", vpath)
        assert spec is not None and spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _VALIDATOR_MOD = mod
    return _VALIDATOR_MOD


def is_banned_identifier(value: str) -> bool:
    """Retorna True se o nome/módulo/caminho viola o banimento permanente (AGENTS.md 2.2)."""
    return bool(_get_validator().BANNED_RE.search(str(value or "")))


def load_registry(path: str = REGISTRY_PATH) -> dict[str, Any]:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def save_registry(data: dict[str, Any], path: str = REGISTRY_PATH) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def list_components(
    category: str | None = None,
    tags: list[str] | set[str] | None = None,
    status: str | None = None,
    registry_path: str = REGISTRY_PATH,
) -> list[dict[str, Any]]:
    """Lista componentes registrados filtrando por categoria, tags e status."""
    reg = load_registry(registry_path)
    items = list(reg.get("components") or [])
    if category:
        if category not in VALID_CATEGORIES:
            raise ValueError(f"categoria 3D inválida: {category}")
        items = [c for c in items if c.get("category") == category]
    if status:
        items = [c for c in items if c.get("status") == status]
    if tags:
        wanted = {t.lower().strip() for t in tags if t}
        items = [
            c for c in items
            if wanted.issubset({str(t).lower() for t in (c.get("tags") or [])})
        ]
    return items


def get_component(component_id: str, registry_path: str = REGISTRY_PATH) -> dict[str, Any]:
    """Busca um componente pelo ID exato ou lança KeyError."""
    reg = load_registry(registry_path)
    for comp in reg.get("components") or []:
        if comp.get("id") == component_id:
            return deepcopy(comp)
    raise KeyError(f"componente 3D não encontrado no registry: {component_id}")


def resolve_params(
    component_id: str,
    overrides: dict[str, Any] | None = None,
    variant: str | None = None,
    registry_path: str = REGISTRY_PATH,
) -> dict[str, Any]:
    """Resolve parâmetros finais: defaults -> variant nomeada -> overrides."""
    comp = get_component(component_id, registry_path=registry_path)
    params_schema = comp.get("params") or {}
    resolved: dict[str, Any] = {
        k: deepcopy(spec.get("default")) for k, spec in params_schema.items()
    }
    if variant:
        variants = comp.get("variants") or {}
        if variant not in variants:
            raise ValueError(
                f"variante '{variant}' não existe em '{component_id}' "
                f"(disponíveis: {', '.join(sorted(variants)) or 'nenhuma'})"
            )
        resolved.update(deepcopy(variants[variant]))
        if component_id == "char_clay_bonequinho_v1":
            resolved["variant"] = variant
    elif component_id == "char_clay_bonequinho_v1" and overrides and overrides.get("variant"):
        selected = overrides["variant"]
        if selected in (comp.get("variants") or {}):
            resolved.update(deepcopy(comp["variants"][selected]))
    if overrides:
        for k, v in overrides.items():
            if k in params_schema:
                spec = params_schema[k]
                allowed = spec.get("enum")
                if allowed is not None and v not in allowed:
                    raise ValueError(
                        f"valor inválido para '{component_id}.{k}': {v!r} (esperado um de {allowed})"
                    )
            resolved[k] = deepcopy(v)
    return resolved


def compose_spec(
    entries: list[dict[str, Any]],
    registry_path: str = REGISTRY_PATH,
) -> list[dict[str, Any]]:
    """Valida e resolve um mapa de componentes de vídeo em um plano pronto para o Blender.

    Cada entrada aceita: {"id": "...", "variant": "...", "params": {...}, "role": "..."}.
    """
    plan: list[dict[str, Any]] = []
    for idx, entry in enumerate(entries):
        cid = str(entry.get("id") or "").strip()
        if not cid:
            raise ValueError(f"entrada #{idx} sem 'id'")
        if is_banned_identifier(cid):
            raise ValueError(f"componente banido não pode ser composto: {cid}")
        comp = get_component(cid, registry_path=registry_path)
        if is_banned_identifier(comp.get("module", "")) or is_banned_identifier(comp.get("entrypoint", "")):
            raise ValueError(f"módulo/entrypoint banido em {cid}")
        if comp.get("status") == "deprecated":
            raise ValueError(f"componente '{cid}' está deprecated; use versão atual")
        resolved = resolve_params(
            cid,
            overrides=entry.get("params"),
            variant=entry.get("variant"),
            registry_path=registry_path,
        )
        plan.append({
            "id": cid,
            "role": entry.get("role") or comp.get("category"),
            "category": comp["category"],
            "module": comp["module"],
            "entrypoint": comp["entrypoint"],
            "variant": entry.get("variant"),
            "params": resolved,
            "subComponents": list(comp.get("subComponents") or []),
        })
    return plan


def load_component_callable(component_id: str, registry_path: str = REGISTRY_PATH):
    """Carrega dinamicamente a função Python do componente (usar dentro do Blender)."""
    comp = get_component(component_id, registry_path=registry_path)
    mod_rel = comp["module"]
    if is_banned_identifier(mod_rel) or is_banned_identifier(comp["entrypoint"]):
        raise ValueError(f"componente banido: {component_id}")
    mod_path = os.path.join(REPO_ROOT, mod_rel)
    if not os.path.isfile(mod_path):
        raise FileNotFoundError(f"módulo do componente não encontrado: {mod_path}")
    spec = importlib.util.spec_from_file_location(f"tsf_lib3d_{component_id}", mod_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"não foi possível carregar módulo {mod_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    fn = getattr(mod, comp["entrypoint"], None)
    if not callable(fn):
        raise AttributeError(f"entrypoint '{comp['entrypoint']}' não encontrado em {mod_rel}")
    return fn


def build_in_blender(
    component_id: str,
    overrides: dict[str, Any] | None = None,
    variant: str | None = None,
    registry_path: str = REGISTRY_PATH,
    **extra_kwargs: Any,
) -> Any:
    """Resolve parâmetros e instancia o componente dentro de uma cena Blender (bpy)."""
    fn = load_component_callable(component_id, registry_path=registry_path)
    params = resolve_params(
        component_id, overrides=overrides, variant=variant, registry_path=registry_path
    )
    params.update(extra_kwargs)
    return fn(**params)


def register_usage(
    component_id: str,
    video_slug: str,
    save: bool = False,
    registry_path: str = REGISTRY_PATH,
) -> dict[str, Any]:
    """Adiciona video_slug em usedInVideos do componente (sem duplicar)."""
    reg = load_registry(registry_path)
    for comp in reg.get("components") or []:
        if comp.get("id") == component_id:
            used = list(comp.get("usedInVideos") or [])
            if video_slug not in used:
                used.append(video_slug)
                comp["usedInVideos"] = used
            if save:
                save_registry(reg, registry_path)
            return deepcopy(comp)
    raise KeyError(f"componente 3D não encontrado no registry: {component_id}")
