#!/usr/bin/env python3
"""Auditor estático de densidade visual para scripts de cenas 3D (padrão 3D v2 — Cena Rica).

Uso:
  python tools/audit-3d-scene.py <caminho-script-3d.py> [--json]
"""
import argparse
import ast
import json
import os
import re
import sys

_WS = "work" + "space"
ABS_PATH_RE = re.compile(r"(/Users/|/home/|/%s/|[A-Za-z]:\\)" % _WS)
KIT_CALL_TOKENS = (
    "env_", "character_v2", "person", "gauge_3d", "timer_3d", "progress_bar_3d",
    "badge_check_3d", "badge_x_3d", "magnifier_ring_3d", "split_divider_3d",
    "cutaway_slab_3d", "water_jet_3d", "particle_burst_3d", "hero_product_stage",
    "prop_", "lighting_preset", "product_set",
)


def _count_calls(fn_node):
    names = []
    for node in ast.walk(fn_node):
        if isinstance(node, ast.Call):
            fn = node.func
            if isinstance(fn, ast.Name):
                names.append(fn.id)
            elif isinstance(fn, ast.Attribute):
                names.append(fn.attr)
    return names


def audit_file(path):
    errors = []
    warns = []
    info = {}
    if not os.path.isfile(path):
        return ["arquivo não encontrado: %s" % path], [], {}
    src = open(path, encoding="utf-8").read()
    if "TODO_AGENT" in src:
        errors.append("ainda há marcadores TODO_AGENT no script de cenas")
    for idx, line in enumerate(src.splitlines(), 1):
        stripped = line.strip()
        if stripped.startswith("#"):
            continue
        if ABS_PATH_RE.search(line):
            errors.append("linha %d contém caminho absoluto proibido: %s" % (idx, stripped[:100]))
    try:
        tree = ast.parse(src, filename=path)
    except SyntaxError as exc:
        return ["erro de sintaxe Python: %s" % exc], warns, info

    shot_fns = []
    has_cover = False
    imports_kit = ("scene_kit3d" in src)
    imports_char = ("character3d" in src)
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            if re.fullmatch(r"s\d{2}", node.name):
                shot_fns.append(node)
            elif node.name == "s_cover":
                has_cover = True

    if not imports_kit:
        warns.append("script não importa scene_kit3d (recomendado no padrão 3D v2)")
    if not imports_char:
        warns.append("script não importa character3d (obrigatório para personagem identificável)")
    if len(shot_fns) < 12:
        errors.append("poucos shots definidos (%d; mínimo esperado: 12)" % len(shot_fns))
    if not has_cover:
        warns.append("função s_cover() ausente (recomendada para capa dedicada 3D)")

    shot_stats = []
    for fn in shot_fns:
        calls = _count_calls(fn)
        has_ev = any(c in ("EV", "EVF", "pop", "vanish", "camera") for c in calls)
        has_cam = any(c in ("camera", "cam_dolly_arc", "orbit", "move", "product_set", "hero_product_stage") for c in calls)
        rich_hits = [c for c in calls if any(c.startswith(tok) or c == tok for tok in KIT_CALL_TOKENS)]
        primitive_hits = [c for c in calls if c in ("cube", "sphere", "cylinder", "fuzzy_pill", "fiber_tube", "metaball_blob")]
        total_scene_calls = len(rich_hits) + len(primitive_hits)
        if not has_ev:
            errors.append("shot %s não registra evento visual (EV/EVF/pop/camera)" % fn.name)
        if not has_cam:
            errors.append("shot %s não anima câmera (camera/cam_dolly_arc/orbit/hero_product_stage)" % fn.name)
        if len(rich_hits) == 0 and len(primitive_hits) <= 2:
            errors.append("shot %s parece vazio/simples demais (%d primitiva(s), 0 componente 3D v2)" % (fn.name, len(primitive_hits)))
        elif total_scene_calls <= 3 and "hero_product_stage" not in rich_hits:
            warns.append("shot %s tem poucos elementos (%d chamadas); avalie aplicar Regra das 3 Camadas" % (fn.name, total_scene_calls))
        shot_stats.append({
            "shot": fn.name,
            "richComponents": len(rich_hits),
            "primitives": len(primitive_hits),
            "hasEvent": has_ev,
            "hasCamera": has_cam,
        })

    info = {
        "shots": len(shot_fns),
        "hasCoverFn": has_cover,
        "importsSceneKit": imports_kit,
        "importsCharacter": imports_char,
        "avgRichPerShot": round(sum(s["richComponents"] for s in shot_stats) / max(1, len(shot_stats)), 2),
        "shotStats": shot_stats,
    }
    return errors, warns, info


def main(argv=None):
    ap = argparse.ArgumentParser(description="Audita densidade visual e regras de script 3D Blender (padrão 3D v2).")
    ap.add_argument("script")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    errors, warns, info = audit_file(a.script)
    if a.json:
        print(json.dumps({"passed": len(errors) == 0, "errors": errors, "warnings": warns, "info": info}, ensure_ascii=False, indent=2))
    else:
        for w in warns:
            print("AVISO " + w)
        for e in errors:
            print("FALHA " + e)
        if not errors:
            print("ok: %d shots auditados, s_cover=%s, média %.2f componentes 3D v2/shot" % (
                info.get("shots", 0), info.get("hasCoverFn"), info.get("avgRichPerShot", 0.0)))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
