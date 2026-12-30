#!/usr/bin/env python3
"""Validador automático de atuação de corpo inteiro (não-boca) e grounding (anti-flutuação) em cenas Blender 3D.

Uso dentro do Blender:
  blender --background --python tools/check-3d-acting-and-grounding.py -- \
    --scenes-dir work/<slug>/blender/scenes --out work/<slug>/qa/acting-grounding.json

Uso standalone para conferir relatório já gerado:
  python3 tools/check-3d-acting-and-grounding.py --verify work/<slug>/qa/acting-grounding.json
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import os
import sys

MIN_NON_MOUTH_MOTION = 0.035  # deslocamento/rotação combinada mínima por personagem num plano de diálogo
MAX_FLOAT_DRIFT_Z = 0.10      # elevação máxima aceitável (em metros) acima do Z de contato inicial sem tag de salto
MOUTH_TOKENS = ("mouth", "jaw", "lip", "boca", "queixo", "viseme")
CHAR_PREFIXES = ("char_", "CHAR_", "rig_", "RIG_", "actor_", "ACTOR_", "bia", "leo")


def _is_mouth_name(name: str) -> bool:
    low = name.lower()
    return any(tok in low for tok in MOUTH_TOKENS)


def _is_char_root(obj) -> bool:
    low = obj.name.lower()
    if obj.type == "ARMATURE":
        return True
    if any(low.startswith(p.lower()) for p in CHAR_PREFIXES) and obj.parent is None:
        return True
    return False


def analyze_blend(blend_path: str, step: int = 4) -> dict:
    import bpy
    from mathutils import Vector

    bpy.ops.wm.open_mainfile(filepath=blend_path)
    scene = bpy.context.scene
    f_start = scene.frame_start
    f_end = scene.frame_end
    shot_id = os.path.splitext(os.path.basename(blend_path))[0]

    # Single-frame shots (e.g. cover) only get grounding check
    frames = list(range(f_start, f_end + 1, max(1, step)))
    if f_end not in frames:
        frames.append(f_end)

    roots = [o for o in scene.objects if _is_char_root(o)]
    char_data = {}
    for r in roots:
        children = [o for o in scene.objects if o == r or _has_ancestor(o, r)]
        char_data[r.name] = {
            "root": r,
            "children": children,
            "is_armature": r.type == "ARMATURE",
            "z_min_series": [],
            "root_z_series": [],
            "motion_energy": 0.0,
            "prev_poses": None,
            "trajectory": [],
        }

    for f in frames:
        scene.frame_set(f)
        depsgraph = bpy.context.evaluated_depsgraph_get()
        for cname, info in char_data.items():
            r = info["root"]
            eval_r = r.evaluated_get(depsgraph)
            root_z = eval_r.matrix_world.translation.z
            info["root_z_series"].append((f, round(root_z, 4)))

            # Lowest world Z across character meshes (excluding hair/accessories if possible)
            min_z = None
            for ch in info["children"]:
                if ch.type == "MESH" and not ch.hide_render:
                    ev = ch.evaluated_get(depsgraph)
                    for corner in ev.bound_box:
                        wz = (ev.matrix_world @ Vector(corner)).z
                        if min_z is None or wz < min_z:
                            min_z = wz
            if min_z is not None:
                info["z_min_series"].append((f, round(min_z, 4)))

            # Non-mouth motion energy
            cur_poses = {}
            if info["is_armature"]:
                for pb in eval_r.pose.bones:
                    if _is_mouth_name(pb.name):
                        continue
                    loc = pb.matrix.translation
                    rot = pb.matrix.to_euler()
                    cur_poses[pb.name] = (loc.x, loc.y, loc.z, rot.x, rot.y, rot.z)
            for ch in info["children"]:
                if _is_mouth_name(ch.name):
                    continue
                ev = ch.evaluated_get(depsgraph)
                loc = ev.matrix_world.translation
                rot = ev.matrix_world.to_euler()
                cur_poses[f"obj:{ch.name}"] = (loc.x, loc.y, loc.z, rot.x, rot.y, rot.z)

            if info["prev_poses"] is not None:
                step_delta = 0.0
                for k, v in cur_poses.items():
                    pv = info["prev_poses"].get(k)
                    if pv is None:
                        continue
                    d_pos = math.sqrt((v[0]-pv[0])**2 + (v[1]-pv[1])**2 + (v[2]-pv[2])**2)
                    d_rot = math.sqrt((v[3]-pv[3])**2 + (v[4]-pv[4])**2 + (v[5]-pv[5])**2)
                    step_delta += d_pos + 0.35 * d_rot
                info["motion_energy"] += step_delta
                info["trajectory"].append(round(step_delta, 4))
            info["prev_poses"] = cur_poses

    errors = []
    warnings = []
    characters_report = {}

    is_multi_frame = (f_end - f_start) >= 12
    for cname, info in char_data.items():
        z_vals = [z for _, z in info["z_min_series"]] or [z for _, z in info["root_z_series"]]
        z_base = min(z_vals) if z_vals else 0.0
        z_max = max(z_vals) if z_vals else 0.0
        z_drift = round(z_max - z_base, 4)
        energy = round(info["motion_energy"], 4)

        characters_report[cname] = {
            "nonMouthMotionEnergy": energy,
            "zMinBase": round(z_base, 4),
            "zMinMax": round(z_max, 4),
            "zDrift": z_drift,
            "framesSampled": len(frames),
        }

        if is_multi_frame and energy < MIN_NON_MOUTH_MOTION:
            errors.append(
                f"{shot_id}/{cname}: atuação insuficiente (energia não-boca={energy:.4f} < {MIN_NON_MOUTH_MOTION}; "
                "parece boneco parado / só lip-sync)"
            )
        if is_multi_frame and z_drift > MAX_FLOAT_DRIFT_Z:
            errors.append(
                f"{shot_id}/{cname}: possível flutuação detectada (zDrift={z_drift:.3f}m > {MAX_FLOAT_DRIFT_Z}m; "
                f"zBase={z_base:.3f}m, zMax={z_max:.3f}m)"
            )

    # Check if two characters have identical motion trajectories
    names = list(char_data.keys())
    if is_multi_frame and len(names) >= 2:
        t0 = char_data[names[0]]["trajectory"]
        t1 = char_data[names[1]]["trajectory"]
        if t0 and t0 == t1:
            errors.append(f"{shot_id}: personagens {names[0]} e {names[1]} têm curvas de movimento idênticas")

    return {
        "shot": shot_id,
        "frames": [f_start, f_end],
        "characters": characters_report,
        "errors": errors,
        "warnings": warnings,
    }


def _has_ancestor(obj, root) -> bool:
    p = obj.parent
    while p is not None:
        if p == root:
            return True
        p = p.parent
    return False


def verify_report(path: str) -> int:
    data = json.load(open(path, encoding="utf-8"))
    errs = data.get("errors") or []
    if errs:
        for e in errs:
            print("FALHA:", e)
        return 1
    print(f"OK: atuação e grounding aprovados ({len(data.get('shots') or [])} planos)")
    return 0


def main() -> int:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenes-dir", help="Directory containing *.blend shot files")
    ap.add_argument("--blend", help="Single .blend file")
    ap.add_argument("--out", help="Output JSON report path")
    ap.add_argument("--step", type=int, default=4, help="Frame sampling step (default: 4)")
    ap.add_argument("--verify", help="Verify an existing JSON report without Blender")
    args = ap.parse_args(argv)

    if args.verify:
        return verify_report(args.verify)

    blends = []
    if args.blend:
        blends.append(args.blend)
    if args.scenes_dir:
        blends.extend(sorted(glob.glob(os.path.join(args.scenes_dir, "*.blend"))))
    if not blends:
        print("Nenhum .blend encontrado.", file=sys.stderr)
        return 2

    shots = []
    all_errors = []
    for b in blends:
        res = analyze_blend(b, step=args.step)
        shots.append(res)
        all_errors.extend(res["errors"])

    report = {
        "ok": len(all_errors) == 0,
        "shots": shots,
        "errors": all_errors,
    }
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(report, fh, ensure_ascii=False, indent=2)

    if all_errors:
        for e in all_errors:
            print("FALHA:", e)
        return 1
    print(f"OK: atuação e grounding aprovados em {len(shots)} planos")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
