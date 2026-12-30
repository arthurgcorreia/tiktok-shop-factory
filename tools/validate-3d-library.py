#!/usr/bin/env python3
"""Valida a integridade da Biblioteca de Componentes 3D (library/3d/registry.json).

Verifica:
  - estrutura obrigatória do registry.json e categorias válidas
  - IDs únicos e no padrão snake_case/kebab-case
  - zero referências a assets/bonecos banidos (AGENTS.md 2.2)
  - existência real no disco de cada module e de cada entrypoint (via AST, sem exigir bpy)
  - validade de variantes contra os enums/parâmetros declarados

Uso:
  python3 tools/validate-3d-library.py
"""
import ast
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REG_PATH = os.path.join(REPO, "library", "3d", "registry.json")
SCHEMA_PATH = os.path.join(REPO, "library", "3d", "registry.schema.json")

VALID_CATEGORIES = {
    "characters", "hair", "beards", "eyebrows", "clothes",
    "accessories", "props", "sets", "materials", "expressions", "animations",
}
VALID_STATUS = {"ready", "planned", "deprecated"}
ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
BANNED_RE = re.compile(
    r"character3d|character_v2\b|man-rigged|human-muscles-rigged|grab3d|"
    r"add_stylized_diorama_human|DioramaHuman",
    re.IGNORECASE,
)


def _find_defs_in_py(path):
    """Extrai nomes de funções/classes top-level via AST (não executa bpy)."""
    with open(path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read(), filename=path)
    names = set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
    return names


def check(registry_path=REG_PATH):
    errors = []
    if not os.path.isfile(SCHEMA_PATH):
        errors.append("library/3d/registry.schema.json ausente")
    if not os.path.isfile(registry_path):
        return errors + [f"registry ausente: {registry_path}"]
    try:
        with open(registry_path, encoding="utf-8") as fh:
            reg = json.load(fh)
    except ValueError as exc:
        return errors + [f"registry.json inválido: {exc}"]

    if not isinstance(reg, dict):
        return errors + ["registry.json precisa ser um objeto JSON"]
    if reg.get("version") != 1:
        errors.append(f"registry.json version inesperada: {reg.get('version')!r}")
    comps = reg.get("components")
    if not isinstance(comps, list) or not comps:
        errors.append("registry.json precisa ter ao menos 1 componente em 'components'")
        return errors

    seen_ids = set()
    ast_cache = {}
    for idx, comp in enumerate(comps):
        prefix = f"components[{idx}]"
        if not isinstance(comp, dict):
            errors.append(f"{prefix}: precisa ser objeto")
            continue
        cid = comp.get("id")
        if not isinstance(cid, str) or not ID_RE.match(cid):
            errors.append(f"{prefix}: id inválido ({cid!r})")
            continue
        prefix = f"component '{cid}'"
        if cid in seen_ids:
            errors.append(f"{prefix}: id duplicado")
        seen_ids.add(cid)

        cat = comp.get("category")
        if cat not in VALID_CATEGORIES:
            errors.append(f"{prefix}: categoria inválida ({cat!r})")

        status = comp.get("status")
        if status not in VALID_STATUS:
            errors.append(f"{prefix}: status inválido ({status!r})")

        mod = str(comp.get("module") or "")
        entry = str(comp.get("entrypoint") or "")
        for field_name, val in (("id", cid), ("module", mod), ("entrypoint", entry)):
            if BANNED_RE.search(val):
                errors.append(f"{prefix}: referência banida em {field_name} ({val})")

        if status == "ready":
            mod_full = os.path.join(REPO, mod)
            if not os.path.isfile(mod_full):
                errors.append(f"{prefix}: módulo não existe no disco ({mod})")
            else:
                if mod_full not in ast_cache:
                    try:
                        ast_cache[mod_full] = _find_defs_in_py(mod_full)
                    except SyntaxError as exc:
                        errors.append(f"{prefix}: erro de sintaxe em {mod}: {exc}")
                        ast_cache[mod_full] = set()
                if entry not in ast_cache[mod_full]:
                    errors.append(f"{prefix}: entrypoint '{entry}' não encontrado em {mod}")

        tags = comp.get("tags")
        if not isinstance(tags, list) or not tags:
            errors.append(f"{prefix}: 'tags' precisa ser lista não vazia")

        params = comp.get("params")
        if not isinstance(params, dict):
            errors.append(f"{prefix}: 'params' precisa ser objeto")
            params = {}

        variants = comp.get("variants")
        if not isinstance(variants, dict):
            errors.append(f"{prefix}: 'variants' precisa ser objeto")
        else:
            for vname, vdata in variants.items():
                if not isinstance(vdata, dict):
                    errors.append(f"{prefix}: variante '{vname}' precisa ser objeto")
                    continue
                for pk, pv in vdata.items():
                    if pk in params and params[pk].get("enum") is not None:
                        if pv not in params[pk]["enum"]:
                            errors.append(
                                f"{prefix}: variante '{vname}' usa valor inválido {pv!r} para '{pk}'"
                            )

        subs = comp.get("subComponents")
        if not isinstance(subs, list):
            errors.append(f"{prefix}: 'subComponents' precisa ser lista")

        thumb = comp.get("previewThumbnail")
        if thumb is not None:
            thumb_full = os.path.join(REPO, thumb)
            if not os.path.isfile(thumb_full):
                errors.append(f"{prefix}: previewThumbnail não existe ({thumb})")

        used = comp.get("usedInVideos")
        if not isinstance(used, list):
            errors.append(f"{prefix}: 'usedInVideos' precisa ser lista")

    return errors


def main():
    errors = check()
    for err in errors:
        print("FALHA " + err)
    if errors:
        print(f"{len(errors)} falha(s) na biblioteca 3D")
        return 1
    reg = json.load(open(REG_PATH, encoding="utf-8"))
    print(f"ok: library/3d/registry.json válido ({len(reg['components'])} componentes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
