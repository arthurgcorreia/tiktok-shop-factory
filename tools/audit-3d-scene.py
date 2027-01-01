#!/usr/bin/env python3
"""Auditor estático de densidade visual para scripts de cenas 3D (padrão 3D v3 — diorama clay).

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
    # Componentes dos três vídeos de 01/01/2027.
    "build_new_year_bedroom", "build_eye_ear_stimuli", "add_image_plane",
    "build_photo_room", "build_silhouette_contour",
    "build_summer_fair", "build_hair_diorama",
    "build_follicle_cutaway", "add_photo_card", "build_leo", "build_caio", "build_bathroom_set", "build_bonequinho", "setup_bonequinho_scene", "build_bonequinho_living_room",
    "env_", "gauge_3d", "timer_3d", "progress_bar_3d",
    "badge_check_3d", "badge_x_3d", "magnifier_ring_3d", "split_divider_3d",
    "cutaway_slab_3d", "water_jet_3d", "particle_burst_3d", "hero_product_stage",
    "prop_", "lighting_preset", "product_set",
    "diorama", "studio_shot", "build_interior", "build_furnished_diorama", "furnish_living",
    "actor", "build_quadruped", "real_product", "hero_photo", "hero_photo_stage",
    "add_heat_waves", "add_sparkles", "add_thermal_arrow", "cam_look", "setup_camera",
    "set_world_and_lights", "real_product_plane",
)
BANNED_TOKENS = (
    "character3d", "character_v2", "man-rigged", "human-muscles-rigged",
    "add_stylized_diorama_human", "DioramaHuman",
)
CAMERA_TOKENS = ("make_camera", 
    "camera", "cam_dolly_arc", "orbit", "move", "product_set", "hero_product_stage",
    "cam_look", "setup_camera", "move_camera",
)
EVENT_TOKENS = ("event", "make_camera", "EV", "EVF", "pop", "vanish", "camera", "cam_look")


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


def _expanded_calls(fn_node, tree, path):
    """Inclui funções auxiliares locais e componentes importados da biblioteca.
    Limita construtores compartilhados ao ramo correspondente ao plano."""
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    search = [
        os.path.dirname(os.path.abspath(path)),
        os.path.join(repo, "library", "3d", "sets"),
        os.path.join(repo, "library", "3d", "props"),
        os.path.join(repo, "library", "3d", "characters"),
        os.path.join(repo, "lib", "blender"),
    ]
    modules = {}

    def load_module(name):
        if name not in modules:
            modules[name] = None
            for d in search:
                f = os.path.join(d, name + ".py")
                if os.path.isfile(f):
                    try:
                        with open(f, encoding="utf-8") as fh:
                            modules[name] = ast.parse(fh.read())
                    except (OSError, SyntaxError):
                        pass
                    break
        return modules[name]

    def defs(t):
        return {n.name: n for n in t.body if isinstance(n, ast.FunctionDef)}

    shot = fn_node.name.replace("scene_", "")
    result = []
    seen = set()

    def walk(t, n, depth):
        ident = (id(t), n.name)
        if ident in seen or depth > 6:
            return
        seen.add(ident)
        local = defs(t)
        direct = {}
        aliases = {}
        for imp in t.body:
            if isinstance(imp, ast.Import):
                for a in imp.names:
                    aliases[a.asname or a.name] = a.name
            elif isinstance(imp, ast.ImportFrom) and imp.module:
                for a in imp.names:
                    direct[a.asname or a.name] = (imp.module, a.name)

        skipped = set()
        for node in ast.walk(n):
            if isinstance(node, ast.If) and id(node) not in skipped:
                vals = []
                test = node.test
                if isinstance(test, ast.Compare) and isinstance(test.left, ast.Name) and test.left.id == "SHOT":
                    for c in test.comparators:
                        if isinstance(c, ast.Constant) and isinstance(c.value, str):
                            vals.append(c.value)
                        elif isinstance(c, (ast.Tuple, ast.List, ast.Set)):
                            vals.extend(e.value for e in c.elts if isinstance(e, ast.Constant))
                    if vals and all(isinstance(op, (ast.Eq, ast.In)) for op in test.ops):
                        other = node.body if shot not in vals else node.orelse
                        for b in other:
                            skipped.update(id(x) for x in ast.walk(b))
        # ast.walk não garante ordem de pais e filhos; repetição abaixo percorre em profundidade.
        def visit(node):
            if isinstance(node, ast.If):
                test = node.test
                vals = []
                if isinstance(test, ast.Compare) and isinstance(test.left, ast.Name) and test.left.id == "SHOT":
                    for c in test.comparators:
                        if isinstance(c, ast.Constant) and isinstance(c.value, str):
                            vals.append(c.value)
                        elif isinstance(c, (ast.Tuple, ast.List, ast.Set)):
                            vals.extend(e.value for e in c.elts if isinstance(e, ast.Constant))
                    if vals and all(isinstance(op, (ast.Eq, ast.In)) for op in test.ops):
                        branch = node.body if shot in vals else node.orelse
                        for b in branch:
                            visit(b)
                        return
            if isinstance(node, ast.Call):
                f = node.func
                name = f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else None)
                if name:
                    result.append(name)
                target_t = None
                target_n = None
                if isinstance(f, ast.Name):
                    if f.id in local:
                        target_t, target_n = t, local[f.id]
                    elif f.id in direct:
                        mod, original = direct[f.id]
                        target_t = load_module(mod)
                        if target_t is not None:
                            target_n = defs(target_t).get(original)
                elif isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id in aliases:
                    target_t = load_module(aliases[f.value.id])
                    if target_t is not None:
                        target_n = defs(target_t).get(f.attr)
                if target_n is not None:
                    walk(target_t, target_n, depth + 1)
            for child in ast.iter_child_nodes(node):
                visit(child)
        visit(n)

    walk(tree, fn_node, 0)
    return result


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
        for tok in BANNED_TOKENS:
            if tok in line:
                errors.append("linha %d usa recurso proibido no padrão 3D v3: %s" % (idx, tok))
    try:
        tree = ast.parse(src, filename=path)
    except SyntaxError as exc:
        return ["erro de sintaxe Python: %s" % exc], warns, info

    shot_fns = []
    has_cover = False
    imports_kit = ("scene_kit3d" in src) or ("diorama3d" in src) or ("clay_studio3d" in src) or ("clay_bonequinho_v1" in src)
    imports_actor = ("clay_actor3d" in src) or ("clay_bonequinho_v1" in src) or ("build_quadruped" in src) or ("actor(" in src)
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            if re.fullmatch(r"s\d{2}", node.name) or ("clay_bonequinho_v1" in src and re.fullmatch(r"scene_s\d{2}[a-z]?", node.name)):
                shot_fns.append(node)
            elif node.name in ("s_cover", "scene_cover"):
                has_cover = True

    if not imports_kit:
        errors.append("script não importa o kit 3D v3 (clay_studio3d / diorama3d / scene_kit3d)")
    if not imports_actor:
        warns.append("script não usa clay_actor3d (personagem clay com vida)")
    if "clay_bonequinho_v1" in src and 0 < len(shot_fns) < 12:
        warns.append("poucos shots definidos (%d; recomendado: planos curtos de 2–3 s)" % len(shot_fns))
    elif len(shot_fns) < 12:
        errors.append("poucos shots definidos (%d; mínimo esperado: 12)" % len(shot_fns))
    if not has_cover:
        warns.append("função s_cover() ausente (recomendada para capa dedicada 3D)")
    if "real_product" not in src and "hero_photo" not in src and "cutout_plane" not in src and "real_product_plane" not in src and "add_image_plane" not in src and "add_photo_card" not in src:
        warns.append("script não mostra o produto pela foto original (real_product / cutout_plane / add_image_plane)")

    shot_stats = []
    for fn in shot_fns:
        calls = _expanded_calls(fn, tree, path) if "clay_bonequinho_v1" in src else _count_calls(fn)
        has_ev = any(c in EVENT_TOKENS for c in calls)
        has_cam = any(c in CAMERA_TOKENS for c in calls)
        rich_hits = [c for c in calls if any(c.startswith(tok) or c == tok for tok in KIT_CALL_TOKENS)]
        primitive_hits = [c for c in calls if c in ("cube", "sphere", "cylinder", "fuzzy_pill", "fiber_tube", "metaball_blob",
                                                    "add_box", "add_sphere", "add_cyl", "add_capsule")]
        total_scene_calls = len(rich_hits) + len(primitive_hits)
        if not has_ev:
            errors.append("shot %s não registra evento visual (EV/EVF/pop/camera/cam_look)" % fn.name)
        if not has_cam:
            errors.append("shot %s não anima câmera (camera/cam_look/setup_camera/hero_product_stage)" % fn.name)
        if len(rich_hits) == 0 and len(primitive_hits) <= 2:
            errors.append("shot %s parece vazio/simples demais (%d primitiva(s), 0 componente 3D v3)" % (fn.name, len(primitive_hits)))
        elif total_scene_calls <= 3 and "hero_product_stage" not in rich_hits and "hero_photo" not in rich_hits:
            warns.append("shot %s tem poucos elementos (%d chamadas); avalie diorama + personagem + efeito" % (fn.name, total_scene_calls))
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
        "importsActor": imports_actor,
        "avgRichPerShot": round(sum(s["richComponents"] for s in shot_stats) / max(1, len(shot_stats)), 2),
        "shotStats": shot_stats,
        "standard": "3d-v3-diorama",
    }
    return errors, warns, info


def main(argv=None):
    ap = argparse.ArgumentParser(description="Audita densidade visual e regras de script 3D Blender (padrão 3D v3).")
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
            print("ok: %d shots auditados, s_cover=%s, média %.2f componentes 3D v3/shot" % (
                info.get("shots", 0), info.get("hasCoverFn"), info.get("avgRichPerShot", 0.0)))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
