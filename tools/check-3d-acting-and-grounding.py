#!/usr/bin/env python3
"""Validador automático de atuação de corpo inteiro (ossos DEF-* avaliados), grounding (anti-flutuação)
e movimento em frames renderizados em cenas Blender 3D.

Uso dentro do Blender:
  blender --background --python tools/check-3d-acting-and-grounding.py -- \
    --scenes-dir work/<slug>/blender/scenes --out work/<slug>/qa/acting-grounding.json

Uso com checagem de frames renderizados (sem precisar de Blender):
  python3 tools/check-3d-acting-and-grounding.py --renders-dir work/<slug>/renders --out work/<slug>/qa/render-motion.json

Uso standalone para conferir relatório já gerado:
  python3 tools/check-3d-acting-and-grounding.py --verify work/<slug>/qa/acting-grounding.json
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import os
import subprocess
import sys

MIN_NON_MOUTH_MOTION = 0.08     # energia mínima de ossos DEF-* (não-boca) no plano
MIN_ARM_DEFORM_MOTION = 0.06    # energia mínima nos ossos DEF-* de braços/antebraços/mãos
MAX_STATIC_WINDOW_SEC = 2.0     # janela máxima aceitável com braços/corpo congelados (s)
STEP_STATIC_THRESH = 0.006      # delta mínimo por passo para não ser considerado congelado
MAX_FLOAT_DRIFT_Z = 0.10        # elevação máxima aceitável (em metros) acima do Z de contato inicial
MIN_RENDER_WINDOW_MAD = 0.75    # diferença média mínima de pixels em janela de 2.5s nos frames renderizados

MOUTH_TOKENS = ("mouth", "jaw", "lip", "boca", "queixo", "viseme", "tongue", "teeth")
ARM_TOKENS = ("upperarm", "upper_arm", "forearm", "hand", "clavicle", "shoulder")
EYE_TOKENS = ("def-eye.", "def-eye_")
CHAR_PREFIXES = ("char_", "CHAR_", "rig_", "RIG_", "actor_", "ACTOR_", "bia", "leo")


def _is_mouth_name(name: str) -> bool:
    low = name.lower()
    return any(tok in low for tok in MOUTH_TOKENS)


def _is_arm_deform_bone(name: str) -> bool:
    low = name.lower()
    return low.startswith("def-") and any(tok in low for tok in ARM_TOKENS) and "finger" not in low


def _is_eye_deform_bone(name: str) -> bool:
    low = name.lower()
    return any(low.startswith(tok) for tok in EYE_TOKENS)


def _is_char_root(obj, all_objs=None) -> bool:
    low = obj.name.lower()
    if "target" in low or "eyelook" in low or "meta-" in low:
        return False
    if obj.type == "ARMATURE":
        return not obj.hide_render
    if any(low.startswith(p.lower()) for p in CHAR_PREFIXES) and obj.parent is None and not obj.hide_render:
        if all_objs and any(o.type == "ARMATURE" and _has_ancestor(o, obj) for o in all_objs):
            return False
        return True
    return False


def _has_ancestor(obj, root) -> bool:
    p = obj.parent
    while p is not None:
        if p == root:
            return True
        p = p.parent
    return False


def analyze_blend(blend_path: str, step: int = 4) -> dict:
    import bpy
    from mathutils import Vector

    bpy.ops.wm.open_mainfile(filepath=blend_path)
    scene = bpy.context.scene
    f_start = scene.frame_start
    f_end = scene.frame_end
    fps = float(scene.render.fps or 30)
    shot_id = os.path.splitext(os.path.basename(blend_path))[0]

    frames = list(range(f_start, f_end + 1, max(1, step)))
    if f_end not in frames:
        frames.append(f_end)

    roots = [o for o in scene.objects if _is_char_root(o, scene.objects)]
    char_data = {}
    for r in roots:
        children = [o for o in scene.objects if o == r or _has_ancestor(o, r)]
        has_def = r.type == "ARMATURE" and any(pb.name.lower().startswith("def-") for pb in r.pose.bones)
        char_data[r.name] = {
            "root": r,
            "children": children,
            "is_armature": r.type == "ARMATURE",
            "has_def_bones": has_def,
            "z_min_series": [],
            "root_z_series": [],
            "motion_energy": 0.0,
            "arm_motion_energy": 0.0,
            "eye_motion_energy": 0.0,
            "prev_poses": None,
            "prev_arm": None,
            "prev_eye": None,
            "trajectory": [],
            "arm_trajectory": [],
            "frame_deltas": [],
        }

    for f in frames:
        scene.frame_set(f)
        depsgraph = bpy.context.evaluated_depsgraph_get()
        for cname, info in char_data.items():
            r = info["root"]
            eval_r = r.evaluated_get(depsgraph)
            root_z = eval_r.matrix_world.translation.z
            info["root_z_series"].append((f, round(root_z, 4)))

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

            cur_poses = {}
            cur_arm = {}
            cur_eye = {}
            if info["is_armature"]:
                for pb in eval_r.pose.bones:
                    if _is_mouth_name(pb.name):
                        continue
                    # Measure EVALUATED DEFORM BONES (DEF-*) when present so broken IK/FK drivers cannot fake motion!
                    if info["has_def_bones"] and not pb.name.lower().startswith("def-"):
                        continue
                    wmat = eval_r.matrix_world @ pb.matrix
                    loc = wmat.translation
                    rot = wmat.to_euler()
                    val = (loc.x, loc.y, loc.z, rot.x, rot.y, rot.z)
                    cur_poses[pb.name] = val
                    if _is_arm_deform_bone(pb.name):
                        cur_arm[pb.name] = val
                    if _is_eye_deform_bone(pb.name):
                        cur_eye[pb.name] = val
            else:
                for ch in info["children"]:
                    if _is_mouth_name(ch.name):
                        continue
                    ev = ch.evaluated_get(depsgraph)
                    loc = ev.matrix_world.translation
                    rot = ev.matrix_world.to_euler()
                    cur_poses[f"obj:{ch.name}"] = (loc.x, loc.y, loc.z, rot.x, rot.y, rot.z)

            def _delta(cur_d, prev_d):
                if prev_d is None or not cur_d:
                    return 0.0
                tot = 0.0
                cnt = 0
                for k, v in cur_d.items():
                    pv = prev_d.get(k)
                    if pv is None:
                        continue
                    d_pos = math.sqrt((v[0]-pv[0])**2 + (v[1]-pv[1])**2 + (v[2]-pv[2])**2)
                    d_rot = math.sqrt((v[3]-pv[3])**2 + (v[4]-pv[4])**2 + (v[5]-pv[5])**2)
                    tot += d_pos + 0.25 * d_rot
                    cnt += 1
                return tot / max(1, cnt) if cnt else 0.0

            if info["prev_poses"] is not None:
                step_d = _delta(cur_poses, info["prev_poses"])
                arm_d = _delta(cur_arm, info["prev_arm"]) if cur_arm else step_d
                eye_d = _delta(cur_eye, info["prev_eye"]) if cur_eye else 0.0
                info["motion_energy"] += step_d
                info["arm_motion_energy"] += arm_d
                info["eye_motion_energy"] += eye_d
                info["trajectory"].append(round(step_d, 5))
                info["arm_trajectory"].append(round(arm_d, 5))
                info["frame_deltas"].append((f, arm_d))

            info["prev_poses"] = cur_poses
            info["prev_arm"] = cur_arm
            info["prev_eye"] = cur_eye

    errors = []
    warnings = []
    characters_report = {}
    is_multi_frame = (f_end - f_start) >= 12
    dt_step = max(1, step) / fps

    for cname, info in char_data.items():
        z_vals = [z for _, z in info["z_min_series"]] or [z for _, z in info["root_z_series"]]
        z_base = min(z_vals) if z_vals else 0.0
        z_max = max(z_vals) if z_vals else 0.0
        z_drift = round(z_max - z_base, 4)
        energy = round(info["motion_energy"], 4)
        arm_energy = round(info["arm_motion_energy"], 4)
        eye_energy = round(info["eye_motion_energy"], 4)

        # Compute longest consecutive static arm/body window in seconds
        max_static_sec = 0.0
        cur_static = 0.0
        for _, ad in info["frame_deltas"]:
            if ad < STEP_STATIC_THRESH:
                cur_static += dt_step
                if cur_static > max_static_sec:
                    max_static_sec = cur_static
            else:
                cur_static = 0.0
        max_static_sec = round(max_static_sec, 2)

        characters_report[cname] = {
            "measuredDeformBones": info["has_def_bones"],
            "nonMouthMotionEnergy": energy,
            "armDeformMotionEnergy": arm_energy,
            "eyeDeformMotionEnergy": eye_energy,
            "maxStaticArmWindowSec": max_static_sec,
            "zMinBase": round(z_base, 4),
            "zMinMax": round(z_max, 4),
            "zDrift": z_drift,
            "framesSampled": len(frames),
        }

        if is_multi_frame and energy < MIN_NON_MOUTH_MOTION:
            errors.append(
                f"{shot_id}/{cname}: atuação insuficiente em ossos DEF-* (energia={energy:.4f} < {MIN_NON_MOUTH_MOTION}; "
                "personagem estático / só lip-sync)"
            )
        if is_multi_frame and info["has_def_bones"] and arm_energy < MIN_ARM_DEFORM_MOTION:
            errors.append(
                f"{shot_id}/{cname}: braços congelados/robóticos em ossos DEF-* (armEnergy={arm_energy:.4f} < {MIN_ARM_DEFORM_MOTION})"
            )
        if is_multi_frame and max_static_sec >= MAX_STATIC_WINDOW_SEC:
            errors.append(
                f"{shot_id}/{cname}: braços/corpo congelados por {max_static_sec:.2f}s seguidos (>= {MAX_STATIC_WINDOW_SEC:.1f}s)"
            )
        if is_multi_frame and z_drift > MAX_FLOAT_DRIFT_Z:
            errors.append(
                f"{shot_id}/{cname}: possível flutuação detectada (zDrift={z_drift:.3f}m > {MAX_FLOAT_DRIFT_Z}m; "
                f"zBase={z_base:.3f}m, zMax={z_max:.3f}m)"
            )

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


def analyze_rendered_frames(renders_dir: str, fps: int = 30) -> dict:
    """Verifica movimento real diretamente nos frames PNG renderizados para pegar congelamentos pós-render."""
    import numpy as np

    shot_dirs = []
    if glob.glob(os.path.join(renders_dir, "*.png")):
        shot_dirs.append(renders_dir)
    for sub in sorted(os.listdir(renders_dir)):
        sp = os.path.join(renders_dir, sub)
        if os.path.isdir(sp) and glob.glob(os.path.join(sp, "*.png")):
            shot_dirs.append(sp)

    errors = []
    shots = []
    step = max(1, int(round(fps * 0.5)))  # amostra a cada 0.5 s

    for sdir in shot_dirs:
        pngs = sorted(glob.glob(os.path.join(sdir, "*.png")))
        if len(pngs) < step * 3:
            continue
        sampled = pngs[::step]
        mads = []
        prev = None
        for p in sampled:
            raw = subprocess.check_output(
                ["ffmpeg", "-nostdin", "-v", "error", "-i", p, "-vf", "scale=160:284", "-f", "rawvideo", "-pix_fmt", "gray", "-"]
            )
            arr = np.frombuffer(raw, dtype=np.uint8).astype(np.float32)
            if prev is not None and len(arr) == len(prev):
                mads.append(float(np.mean(np.abs(arr - prev))))
            prev = arr

        max_freeze_sec = 0.0
        cur = 0.0
        for m in mads:
            if m < MIN_RENDER_WINDOW_MAD:
                cur += 0.5
                max_freeze_sec = max(max_freeze_sec, cur)
            else:
                cur = 0.0

        sname = os.path.basename(os.path.normpath(sdir))
        mean_mad = round(sum(mads) / max(1, len(mads)), 3)
        shots.append({
            "shot": sname,
            "frames": len(pngs),
            "meanHalfSecMAD": mean_mad,
            "maxFrozenWindowSec": round(max_freeze_sec, 2),
        })
        if max_freeze_sec >= 2.5:
            errors.append(
                f"render/{sname}: frames renderizados congelados por {max_freeze_sec:.1f}s (MAD < {MIN_RENDER_WINDOW_MAD})"
            )

    return {"ok": len(errors) == 0, "renderedShots": shots, "errors": errors}


def verify_report(path: str) -> int:
    data = json.load(open(path, encoding="utf-8"))
    errs = data.get("errors") or []
    if errs:
        for e in errs:
            print("FALHA:", e)
        return 1
    print(f"OK: atuação (DEF-*), grounding e movimento aprovados ({len(data.get('shots') or [])} planos)")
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
    ap.add_argument("--renders-dir", help="Directory with rendered PNG frame folders to verify pixel motion")
    ap.add_argument("--out", help="Output JSON report path")
    ap.add_argument("--step", type=int, default=4, help="Frame sampling step (default: 4)")
    ap.add_argument("--fps", type=int, default=30, help="FPS for rendered-frames motion check")
    ap.add_argument("--verify", help="Verify an existing JSON report without Blender")
    args = ap.parse_args(argv)

    if args.verify:
        return verify_report(args.verify)

    blends = []
    if args.blend:
        blends.append(args.blend)
    if args.scenes_dir:
        blends.extend(sorted(glob.glob(os.path.join(args.scenes_dir, "*.blend"))))

    shots = []
    all_errors = []
    for b in blends:
        res = analyze_blend(b, step=args.step)
        shots.append(res)
        all_errors.extend(res["errors"])

    render_rep = None
    if args.renders_dir:
        render_rep = analyze_rendered_frames(args.renders_dir, fps=args.fps)
        all_errors.extend(render_rep["errors"])

    if not blends and not args.renders_dir:
        print("Nenhum .blend ou --renders-dir informado.", file=sys.stderr)
        return 2

    report = {
        "ok": len(all_errors) == 0,
        "shots": shots,
        "renderedFrames": render_rep,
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
    print(f"OK: atuação (DEF-*), grounding e movimento aprovados ({len(shots)} planos)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
