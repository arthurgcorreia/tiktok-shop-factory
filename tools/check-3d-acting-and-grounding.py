#!/usr/bin/env python3
"""Validador automático de atuação natural/contida (ossos DEF-* avaliados), limites articulares
(pulsos e olhos), grounding (anti-flutuação e anti-afundamento) e movimento em frames renderizados.

Princípio (30/12/2026):
  - Holds e repouso são PERMITIDOS (removida a regra antiga de braço obrigado a mexer a cada 2s).
  - Bloqueia TANTO boneco estático/morto QUANTO convulsão/tremor (excesso de energia, jitter,
    ouvinte agitado, pulso torcido > 65 deg, olho virado > 32 deg, pés afundados no chão).

Uso dentro do Blender:
  blender --background --python tools/check-3d-acting-and-grounding.py -- \
    --scenes-dir work/<slug>/blender/scenes --out work/<slug>/qa/acting-grounding.json \
    [--acting-map work/<slug>/contracts/acting-map.json]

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

# Floors (prevent completely dead/frozen statue)
MIN_NON_MOUTH_MOTION = 0.04          # energia mínima total de ossos de deformação (não-boca) no plano
MIN_CLAVICLE_RANGE_DEG = 2.5         # excursão mínima (deg) de clavícula/ombro — bloqueia ombros travados
MIN_SPINE_RANGE_DEG = 1.2            # excursão mínima (deg) de coluna/tronco — bloqueia tronco rígido
RETIRED_CLOUDRIG_TOKENS = ("rig-snow", "rig-rain")
# Desde 30/12/2026 (14:40 BRT, decisão do Arthur): produções 3D novas NÃO têm humanos atuando.
# Rocketbox, Snow/Rain (CloudRig) e humanos procedurais ficam aposentados; elenco = animais
# estilizados, objetos/mascotes expressivos ou cenas explicativas. O QA não exige ossos humanos.
MAX_BONEQUINHO_ENERGY_PER_SEC = 2.5   # teto de energia/s para bonequinhos de massinha (pulinho/aceno/squash)
MAX_BONEQUINHO_JITTER = 0.08          # teto de tremor para bonequinhos
RETIRED_HUMAN_NAME_TOKENS = (
    "rocketbox", "rig-snow", "rig-rain", "rig_snow", "rig_rain", "studio_human", "stylized_human",
    "bip01", "character3d", "character_v2", "dioramahuman",
)
HUMAN_SKELETON_MARKERS = ("bip01", "def-spine", "def-upper_arm", "def-upperarm", "def-clavicle", "def-shoulder", "def-thigh")
NONHUMAN_ROOT_PREFIXES = ("animal_", "mascot_", "mascote_", "obj_", "object_", "explainer_", "subj_", "prop_char_", "creature_")
MIN_MAPPED_ACTION_MOTION = 0.015     # movimento mínimo mensurável (inclui escala) na janela de uma ação mapeada v2


# Upper limits (prevent seizure/convulsion, hyperactive listener, broken wrists, rolled eyes)
MAX_NON_MOUTH_ENERGY_PER_SEC = 0.25  # teto de energia média/s de corpo inteiro
MAX_ARM_ENERGY_PER_SEC = 0.25        # teto de energia média/s de braços (speaker)
MAX_LISTENER_ARM_ENERGY_PER_SEC = 0.095 # teto de braços quando personagem está OUVINDO (permite respiração/peso natural de mocap)
MAX_ARM_JITTER = 0.020               # teto de aceleração/tremor médio (|delta[t] - delta[t-1]|) nos braços
MAX_EYE_ENERGY_PER_SEC = 0.15        # teto de energia média/s nos olhos (evita tremor ocular)
MAX_WRIST_ANGLE_DEG = 65.0           # ângulo máximo local mão vs antebraço (evita pulso torcido/dobrado para trás)
MAX_EYE_ANGLE_DEG = 32.0             # ângulo máximo local olho vs cabeça (evita olho virado mostrando só o branco)

# Grounding (anti-float and anti-sink)
MAX_FLOAT_DRIFT_Z = 0.10             # elevação máxima aceitável (m) acima do Z de contato inicial
MIN_GROUND_Z = -0.025                # profundidade mínima aceitável (m) abaixo do chão Z=0

# Rendered frames freeze check
MIN_RENDER_WINDOW_MAD = 0.65         # diferença média mínima de pixels em janela de 3.0s nos frames renderizados
STEP_STATIC_THRESH = 0.006           # usado apenas como métrica informativa de holds

MOUTH_TOKENS = ("mouth", "jaw", "lip", "boca", "queixo", "viseme", "tongue", "teeth")
ARM_TOKENS = ("upperarm", "upper_arm", "forearm", "hand", "clavicle", "shoulder")
EYE_TOKENS = ("def-eye.", "def-eye_")
CHAR_PREFIXES = ("char_", "CHAR_", "rig_", "RIG_", "actor_", "ACTOR_", "bia", "leo")


def _is_mouth_name(name: str) -> bool:
    low = name.lower()
    return any(tok in low for tok in MOUTH_TOKENS)


def _is_arm_deform_bone(name: str) -> bool:
    low = name.lower()
    is_skel = low.startswith("def-") or low.startswith("bip01 ")
    return is_skel and any(tok in low for tok in ARM_TOKENS) and "finger" not in low


def _is_clavicle_bone(name: str) -> bool:
    low = name.lower()
    return (low.startswith("def-") or low.startswith("bip01 ")) and ("clavicle" in low or "shoulder" in low)


def _is_spine_bone(name: str) -> bool:
    low = name.lower()
    return (low.startswith("def-") or low.startswith("bip01 ")) and ("spine" in low or "chest" in low)


def _is_eye_deform_bone(name: str) -> bool:
    low = name.lower()
    return any(low.startswith(tok) for tok in EYE_TOKENS) or low in ("bip01 leye", "bip01 reye")


def _is_char_root(obj, all_objs=None) -> bool:
    low = obj.name.lower()
    if "target" in low or "eyelook" in low or "meta-" in low:
        return False
    if obj.type == "ARMATURE":
        return not obj.hide_render
    if any(low.startswith(p) for p in NONHUMAN_ROOT_PREFIXES) and obj.parent is None and not obj.hide_render:
        if all_objs and any(o.type == "ARMATURE" and _has_ancestor(o, obj) for o in all_objs):
            return False
        return True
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


def _rot_angle_deg(mat_a, mat_b) -> float:
    """Angular difference in degrees between two 3x3 rotation matrices."""
    rel = mat_a.inverted() @ mat_b
    q = rel.to_quaternion().normalized()
    w = max(-1.0, min(1.0, abs(q.w)))
    return math.degrees(2.0 * math.acos(w))


def _match_acting_map_char(rig_name: str, acting_map: dict | None) -> str | None:
    if not acting_map:
        return None
    low = rig_name.lower()
    for c in list(acting_map.get("characters", []) or []) + list(acting_map.get("subjects", []) or []):
        cname = str(c.get("name") or "")
        crig = str(c.get("rig") or "").lower()
        if cname and (cname.lower() in low or (crig and crig in low)):
            return cname
    return None



def _is_retired_human(root, children) -> bool:
    names = [root.name.lower()] + [c.name.lower() for c in children]
    if any(tok in n for n in names for tok in RETIRED_HUMAN_NAME_TOKENS):
        return True
    if root.type == "ARMATURE":
        bones = [b.name.lower() for b in root.data.bones]
        hits = sum(1 for m in HUMAN_SKELETON_MARKERS if any(b.startswith(m) for b in bones))
        if hits >= 2 or any(b.startswith("bip01") for b in bones):
            return True
    return False



def _map_kind(map_char, acting_map):
    if not map_char or not acting_map:
        return None
    for c in acting_map.get("subjects", []) or []:
        if str(c.get("name")) == map_char:
            return c.get("subjectKind")
    return None


def analyze_blend(blend_path: str, step: int = 4, acting_map: dict | None = None) -> dict:
    import bpy
    from mathutils import Vector

    bpy.ops.wm.open_mainfile(filepath=blend_path)
    scene = bpy.context.scene
    f_start = scene.frame_start
    f_end = scene.frame_end
    fps = float(scene.render.fps or 30)
    duration_sec = max(0.5, (f_end - f_start + 1) / fps)
    shot_id = os.path.splitext(os.path.basename(blend_path))[0]

    frames = list(range(f_start, f_end + 1, max(1, step)))
    if f_end not in frames:
        frames.append(f_end)

    roots = [o for o in scene.objects if _is_char_root(o, scene.objects)]
    char_data = {}
    for r in roots:
        children = [o for o in scene.objects if o == r or _has_ancestor(o, r)]
        has_def = r.type == "ARMATURE" and any(pb.name.lower().startswith("def-") for pb in r.pose.bones)
        # Precompute rest relative rotations for wrists and eyes so angle checks measure true anatomical bend
        rest_wrist_rel = {}
        rest_eye_rel = {}
        if r.type == "ARMATURE":
            for side in (".L", ".R"):
                bs = "L" if side == ".L" else "R"
                hb = (
                    r.data.bones.get(f"DEF-Hand{side}")
                    or r.data.bones.get(f"DEF-hand{side}")
                    or r.data.bones.get(f"DEF-Wrist{side}")
                    or r.data.bones.get(f"Bip01 {bs} Hand")
                )
                fb = (
                    r.data.bones.get(f"DEF-Forearm2{side}")
                    or r.data.bones.get(f"DEF-Forearm_2{side}")
                    or r.data.bones.get(f"DEF-Forearm1{side}")
                    or r.data.bones.get(f"DEF-Forearm_1{side}")
                    or r.data.bones.get(f"DEF-forearm{side}")
                    or r.data.bones.get(f"Bip01 {bs} Forearm")
                )
                if hb and fb:
                    rest_wrist_rel[side] = (hb.name, fb.name, (fb.matrix_local.to_3x3().inverted() @ hb.matrix_local.to_3x3()).normalized())
                eb = r.data.bones.get(f"DEF-Eye{side}") or r.data.bones.get(f"DEF-eye{side}")
                hdb = r.data.bones.get("DEF-Head") or r.data.bones.get("DEF-head") or (eb.parent if eb else None)
                if eb and hdb:
                    rest_eye_rel[side] = (eb.name, hdb.name, (hdb.matrix_local.to_3x3().inverted() @ eb.matrix_local.to_3x3()).normalized())

        char_data[r.name] = {
            "root": r,
            "children": children,
            "is_armature": r.type == "ARMATURE",
            "has_def_bones": has_def,
            "map_char": _match_acting_map_char(r.name, acting_map),
            "rest_wrist_rel": rest_wrist_rel,
            "rest_eye_rel": rest_eye_rel,
            "z_min_series": [],
            "root_z_series": [],
            "motion_energy": 0.0,
            "arm_motion_energy": 0.0,
            "eye_motion_energy": 0.0,
            "max_wrist_deg": 0.0,
            "max_eye_deg": 0.0,
            "prev_poses": None,
            "prev_arm": None,
            "prev_eye": None,
            "trajectory": [],
            "arm_trajectory": [],
            "frame_deltas": [],
            "clavicle_quats": {},
            "spine_quats": {},
            "uses_native_nla": bool(r.type == "ARMATURE" and r.animation_data and any(len(tr.strips) > 0 for tr in r.animation_data.nla_tracks)),
            "retired_cloudrig": any(tok in r.name.lower() for tok in RETIRED_CLOUDRIG_TOKENS),
            "retired_human": _is_retired_human(r, children),
            "airborne": any(bool(o.get("tts_allow_airborne")) for o in children),
            "scale_series": {},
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
                # Check anatomical wrist & eye angles relative to rest
                for side, (hname, fname, r_rest) in info["rest_wrist_rel"].items():
                    hpb = eval_r.pose.bones.get(hname)
                    fpb = eval_r.pose.bones.get(fname)
                    if hpb and fpb:
                        cur_rel = (fpb.matrix.to_3x3().inverted() @ hpb.matrix.to_3x3()).normalized()
                        ang = _rot_angle_deg(r_rest, cur_rel)
                        if ang > info["max_wrist_deg"]:
                            info["max_wrist_deg"] = ang
                for side, (ename, hdname, r_rest) in info["rest_eye_rel"].items():
                    epb = eval_r.pose.bones.get(ename)
                    hdpb = eval_r.pose.bones.get(hdname)
                    if epb and hdpb:
                        cur_rel = (hdpb.matrix.to_3x3().inverted() @ epb.matrix.to_3x3()).normalized()
                        ang = _rot_angle_deg(r_rest, cur_rel)
                        if ang > info["max_eye_deg"]:
                            info["max_eye_deg"] = ang

                for pb in eval_r.pose.bones:
                    if _is_mouth_name(pb.name):
                        continue
                    if info["has_def_bones"] and not pb.name.lower().startswith("def-"):
                        continue
                    wmat = eval_r.matrix_world @ pb.matrix
                    loc = wmat.translation
                    q = wmat.to_quaternion().normalized()
                    val = (loc.x, loc.y, loc.z, q.w, q.x, q.y, q.z)
                    cur_poses[pb.name] = val
                    if _is_arm_deform_bone(pb.name):
                        cur_arm[pb.name] = val
                    if _is_eye_deform_bone(pb.name):
                        cur_eye[pb.name] = val
                    if _is_clavicle_bone(pb.name):
                        info["clavicle_quats"].setdefault(pb.name, []).append(pb.matrix_basis.to_quaternion().normalized().copy())
                    if _is_spine_bone(pb.name):
                        info["spine_quats"].setdefault(pb.name, []).append(pb.matrix_basis.to_quaternion().normalized().copy())
            else:
                for ch in info["children"]:
                    if _is_mouth_name(ch.name):
                        continue
                    ev = ch.evaluated_get(depsgraph)
                    loc = ev.matrix_world.translation
                    q = ev.matrix_world.to_quaternion().normalized()
                    cur_poses[f"obj:{ch.name}"] = (loc.x, loc.y, loc.z, q.w, q.x, q.y, q.z)
                    sc = ev.matrix_world.to_scale()
                    info["scale_series"].setdefault(ch.name, []).append((sc.x, sc.y, sc.z))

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
                    dot = max(-1.0, min(1.0, abs(v[3]*pv[3] + v[4]*pv[4] + v[5]*pv[5] + v[6]*pv[6])))
                    d_rot = 2.0 * math.acos(dot)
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
        legacy_human_map = bool(acting_map) and str(acting_map.get("schemaVersion")) == "1.0"
        grounding_mode = "bbox"
        if not legacy_human_map and not info["retired_human"]:
            # Sujeitos não humanos: squash/stretch e giro mudam a caixa delimitadora sem sair do chão.
            # Mede o apoio pela origem da raiz (altura acima do menor valor dela) e o afundamento pela caixa.
            root_z = [z for _, z in info["root_z_series"]]
            if root_z:
                z_drift = round(max(root_z) - min(root_z), 4)
                grounding_mode = "root"
                # Afundamento: a caixa também desce quando o sujeito gira/achata. Conta como afundado só
                # se a raiz também desceu abaixo do menor valor dela em mais de |MIN_GROUND_Z|.
                z_base = round(min(0.0, min(root_z) - root_z[0]), 4) if z_base < MIN_GROUND_Z else z_base
        energy = round(info["motion_energy"], 4)
        arm_energy = round(info["arm_motion_energy"], 4)
        eye_energy = round(info["eye_motion_energy"], 4)
        energy_per_sec = round(energy / duration_sec, 4)
        arm_per_sec = round(arm_energy / duration_sec, 4)
        eye_per_sec = round(eye_energy / duration_sec, 4)
        max_wrist_deg = round(info["max_wrist_deg"], 1)
        max_eye_deg = round(info["max_eye_deg"], 1)

        # Jitter metric: mean absolute 2nd difference of arm motion delta
        arm_traj = info["arm_trajectory"]
        if len(arm_traj) >= 3:
            jitter = sum(abs(arm_traj[i] - arm_traj[i - 1]) for i in range(1, len(arm_traj))) / float(len(arm_traj) - 1)
        else:
            jitter = 0.0
        jitter = round(jitter, 5)

        scale_motion = 0.0
        for series in info["scale_series"].values():
            for i in range(1, len(series)):
                scale_motion += sum(abs(series[i][k] - series[i - 1][k]) for k in range(3)) / 3.0
        if not info["is_armature"]:
            energy = round(energy + scale_motion, 4)
            energy_per_sec = round(energy / duration_sec, 4)

        # Informational hold metric (holds are ALLOWED, no longer an error!)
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

        # Listener arm energy per second when acting_map is provided
        listener_arm_per_sec = None
        if acting_map and info["map_char"]:
            l_energy = 0.0
            l_sec = 0.0
            mname = info["map_char"]
            for f_val, ad in info["frame_deltas"]:
                t_s = (f_val - 1) / fps
                for b in acting_map.get("beats", []):
                    if float(b["tStart"]) <= t_s <= float(b["tEnd"]):
                        ent = (b.get("acting") or {}).get(mname) or {}
                        if ent.get("role") == "listener":
                            l_energy += ad
                            l_sec += dt_step
                        break
            if l_sec >= 0.4:
                listener_arm_per_sec = round(l_energy / l_sec, 4)

        def _max_quat_range_deg(qdict):
            mx = 0.0
            for qlist in qdict.values():
                for i in range(len(qlist)):
                    qi = qlist[i]
                    for j in range(i + 1, len(qlist)):
                        ang = math.degrees(qi.rotation_difference(qlist[j]).angle)
                        if ang > mx:
                            mx = ang
            return round(mx, 1)

        clav_range_deg = _max_quat_range_deg(info["clavicle_quats"])
        spine_range_deg = _max_quat_range_deg(info["spine_quats"])

        characters_report[cname] = {
            "measuredDeformBones": info["has_def_bones"],
            "usesNativeNla": info["uses_native_nla"],
            "retiredCloudRig": info["retired_cloudrig"],
            "retiredActingHuman": info["retired_human"],
            "airborneAllowed": info["airborne"],
            "groundingMode": grounding_mode,
            "clavicleMotionRangeDeg": clav_range_deg,
            "spineMotionRangeDeg": spine_range_deg,
            "nonMouthMotionEnergy": energy,
            "nonMouthEnergyPerSec": energy_per_sec,
            "armDeformMotionEnergy": arm_energy,
            "armEnergyPerSec": arm_per_sec,
            "listenerArmEnergyPerSec": listener_arm_per_sec,
            "armJitter": jitter,
            "eyeDeformMotionEnergy": eye_energy,
            "eyeEnergyPerSec": eye_per_sec,
            "maxWristAngleDeg": max_wrist_deg,
            "maxEyeAngleDeg": max_eye_deg,
            "maxStaticArmWindowSec": max_static_sec,
            "zMinBase": round(z_base, 4),
            "zMinMax": round(z_max, 4),
            "zDrift": z_drift,
            "framesSampled": len(frames),
        }

        if info["retired_human"] and not legacy_human_map:
            errors.append(
                f"{shot_id}/{cname}: humano atuando aposentado (Rocketbox / Snow / Rain / humano procedural) — desde 30/12/2026 15:21 BRT use os bonequinhos simples de massinha (char_clay_bonequinho_v1)"
            )
        if info["retired_cloudrig"] and legacy_human_map:
            errors.append(
                f"{shot_id}/{cname}: caminho CloudRig/poses manuais (Snow/Rain) foi APOSENTADO por ombros travados; use char_rocketbox_native_v1 + anim_nla_native_acting_v1"
            )
        if legacy_human_map and is_multi_frame and info["is_armature"] and info["clavicle_quats"] and clav_range_deg < MIN_CLAVICLE_RANGE_DEG:
            errors.append(
                f"{shot_id}/{cname}: ombros/clavículas travados (clavicleMotionRangeDeg={clav_range_deg:.1f} < {MIN_CLAVICLE_RANGE_DEG} deg)"
            )
        if legacy_human_map and is_multi_frame and info["is_armature"] and info["spine_quats"] and spine_range_deg < MIN_SPINE_RANGE_DEG:
            errors.append(
                f"{shot_id}/{cname}: tronco/coluna travado (spineMotionRangeDeg={spine_range_deg:.1f} < {MIN_SPINE_RANGE_DEG} deg)"
            )
        if is_multi_frame and energy < MIN_NON_MOUTH_MOTION:
            errors.append(
                f"{shot_id}/{cname}: personagem completamente estático em ossos DEF-* (energia={energy:.4f} < {MIN_NON_MOUTH_MOTION})"
            )
        # Bonequinhos de massinha (pivôs simples, sem ossos): pulinho, aceno e squash são o movimento
        # natural do estilo; usa tetos próprios, mantendo a trava contra tremor.
        root_obj = info["root"]
        tagged_clay = bool(root_obj.get("clay_bonequinho", False)) if hasattr(root_obj, "get") else False
        bonequinho = (not legacy_human_map) and (not info["is_armature"]) and (tagged_clay or _map_kind(info["map_char"], acting_map) == "clay_bonequinho")
        explainer_clay = (isinstance(acting_map, dict) and acting_map.get("castFormat") in ("clay_bonequinhos", "mixed_bonequinhos")
                          and _map_kind(info["map_char"], acting_map) == "explainer_element")
        energy_cap = MAX_BONEQUINHO_ENERGY_PER_SEC if (bonequinho or explainer_clay) else MAX_NON_MOUTH_ENERGY_PER_SEC
        jitter_cap = MAX_BONEQUINHO_JITTER if bonequinho else MAX_ARM_JITTER
        if is_multi_frame and energy_per_sec > energy_cap:
            errors.append(
                f"{shot_id}/{cname}: agitação excessiva no corpo (energy/s={energy_per_sec:.3f} > {MAX_NON_MOUTH_ENERGY_PER_SEC}; risco de convulsão)"
            )
        if is_multi_frame and info["has_def_bones"] and arm_per_sec > MAX_ARM_ENERGY_PER_SEC:
            errors.append(
                f"{shot_id}/{cname}: braços agitados/convulsivos (armEnergy/s={arm_per_sec:.3f} > {MAX_ARM_ENERGY_PER_SEC})"
            )
        if is_multi_frame and listener_arm_per_sec is not None and listener_arm_per_sec > MAX_LISTENER_ARM_ENERGY_PER_SEC:
            errors.append(
                f"{shot_id}/{cname}: ouvinte mexendo braços demais enquanto o outro fala (listenerArmEnergy/s={listener_arm_per_sec:.3f} > {MAX_LISTENER_ARM_ENERGY_PER_SEC})"
            )
        if is_multi_frame and jitter > jitter_cap:
            errors.append(
                f"{shot_id}/{cname}: tremor/jitter excessivo nos braços (armJitter={jitter:.4f} > {MAX_ARM_JITTER})"
            )
        if is_multi_frame and eye_per_sec > MAX_EYE_ENERGY_PER_SEC and max_eye_deg > 5.0:
            errors.append(
                f"{shot_id}/{cname}: olhos agitados/tremendo (eyeEnergy/s={eye_per_sec:.3f} > {MAX_EYE_ENERGY_PER_SEC})"
            )
        wrist_limit = 88.0 if not info["has_def_bones"] else MAX_WRIST_ANGLE_DEG
        if is_multi_frame and max_wrist_deg > wrist_limit:
            errors.append(
                f"{shot_id}/{cname}: pulso torcido/dobrado além do limite anatômico (maxWristAngle={max_wrist_deg:.1f} deg > {MAX_WRIST_ANGLE_DEG} deg)"
            )
        if is_multi_frame and max_eye_deg > MAX_EYE_ANGLE_DEG:
            errors.append(
                f"{shot_id}/{cname}: rotação ocular extrema / olho virado (maxEyeAngle={max_eye_deg:.1f} deg > {MAX_EYE_ANGLE_DEG} deg)"
            )
        if is_multi_frame and z_drift > MAX_FLOAT_DRIFT_Z and not info["airborne"]:
            errors.append(
                f"{shot_id}/{cname}: possível flutuação detectada (zDrift={z_drift:.3f}m > {MAX_FLOAT_DRIFT_Z}m; zBase={z_base:.3f}m, zMax={z_max:.3f}m)"
            )
        if is_multi_frame and z_base < MIN_GROUND_Z:
            errors.append(
                f"{shot_id}/{cname}: pés/corpo afundados abaixo do chão (zBase={z_base:.3f}m < {MIN_GROUND_Z}m)"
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
        "durationSec": round(duration_sec, 2),
        "characters": characters_report,
        "errors": errors,
        "warnings": warnings,
    }



def _hand_bone(arm, side):
    for n in (f"DEF-Hand.{side}", f"DEF-hand.{side}", f"DEF-Wrist.{side}", f"DEF-Wrist_{side}", f"Bip01 {side} Hand"):
        if arm.pose.bones.get(n):
            return n
    return None


def check_mapped_gestures(acting_map: dict, fps: float, min_disp: float = 0.06) -> list:
    """Every mapped speaker emphasis gesture must produce measurable hand motion in its window,
    and every listener beat must show a visible head reaction. Returns (errors, details)."""
    import bpy
    scene = bpy.context.scene
    errors, details = [], []
    arms = {}
    for o in scene.objects:
        if o.type != "ARMATURE":
            continue
        mc = _match_acting_map_char(o.name, acting_map)
        if mc:
            arms[mc] = o
    def hand_pos(arm, f):
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        ev = arm.evaluated_get(dg)
        out = []
        for side in ("L", "R"):
            n = _hand_bone(arm, side)
            if n:
                out.append((ev.matrix_world @ ev.pose.bones[n].head).copy())
        return out
    def head_rot(arm, f):
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        ev = arm.evaluated_get(dg)
        pb = ev.pose.bones.get("DEF-Head") or ev.pose.bones.get("DEF-head") or ev.pose.bones.get("Bip01 Head")
        if not pb:
            return None
        return (ev.matrix_world @ pb.matrix).to_quaternion()
    for beat in acting_map.get("beats", []):
        for cname, entry in (beat.get("acting") or {}).items():
            arm = arms.get(cname)
            if arm is None:
                continue
            role = entry.get("role")
            if role == "speaker":
                for i, eb in enumerate((entry.get("arms") or {}).get("emphasisBeats") or []):
                    f0 = max(scene.frame_start, int(round(float(eb["tStart"]) * fps)) + 1)
                    f1 = min(scene.frame_end, int(round(float(eb["tEnd"]) * fps)) + 1)
                    base = hand_pos(arm, f0)
                    best = 0.0
                    for f in range(f0, f1 + 1, 2):
                        cur = hand_pos(arm, f)
                        for a_, b_ in zip(base, cur):
                            best = max(best, (a_ - b_).length)
                    end = hand_pos(arm, f1)
                    back = max(((a_ - b_).length for a_, b_ in zip(base, end)), default=0.0)
                    ok = best >= min_disp
                    details.append({"character": cname, "beat": beat.get("id"), "gesture": i, "preset": eb.get("preset"),
                                    "maxHandDispM": round(best, 3), "returnDistM": round(back, 3), "ok": ok})
                    if not ok:
                        errors.append(f"{cname}/{beat.get('id')}: gesto mapeado #{i} ({eb.get('preset')}) não foi executado/visível (deslocamento máx. da mão {best:.3f}m < {min_disp}m)")
            elif role == "listener":
                f0 = max(scene.frame_start, int(round(float(beat["tStart"]) * fps)) + 1)
                f1 = min(scene.frame_end, int(round(float(beat["tEnd"]) * fps)) + 1)
                q0 = head_rot(arm, f0)
                best = 0.0
                if q0 is not None:
                    for f in range(f0, f1 + 1, 2):
                        q = head_rot(arm, f)
                        ang = q0.rotation_difference(q).angle
                        import math as _m
                        ang = min(ang, 2 * _m.pi - ang)
                        best = max(best, _m.degrees(ang))
                ok = best >= 5.0
                details.append({"character": cname, "beat": beat.get("id"), "listenerHeadReactionDeg": round(best, 1), "ok": ok})
                if not ok:
                    errors.append(f"{cname}/{beat.get('id')}: ouvinte sem reação visível de cabeça ({best:.1f} deg < 5 deg)")
    return errors, details


def _subject_roots_v2(acting_map):
    import bpy
    roots = {}
    objs = list(bpy.context.scene.objects)
    cands = [o for o in objs if _is_char_root(o, objs)]
    for sub in acting_map.get("subjects", []):
        n = str(sub.get("name") or "").lower()
        rig = str(sub.get("rig") or "").lower()
        for o in cands:
            low = o.name.lower()
            if (n and n in low) or (rig and rig in low):
                roots[sub["name"]] = o
                break
        if sub.get("name") not in roots and rig:
            # Foto oficial do produto: objeto explícito, sem prefixo de personagem.
            for o in objs:
                nested_prop = sub.get("subjectKind") in ("object", "explainer_element", "animal", "mascot")
                if o.name.lower() == rig and (o.parent is None or nested_prop) and not o.hide_render:
                    roots[sub["name"]] = o
                    break
    return roots


def _subject_state(root):
    import bpy
    dg = bpy.context.evaluated_depsgraph_get()
    objs = [root] + [o for o in bpy.context.scene.objects if _has_ancestor(o, root)]
    state = []
    if root.type == "ARMATURE":
        ev = root.evaluated_get(dg)
        for pb in ev.pose.bones:
            m = ev.matrix_world @ pb.matrix
            state.append((tuple(m.translation), tuple(m.to_quaternion()), tuple(m.to_scale())))
    for o in objs:
        if o.type in ("MESH", "CURVE", "EMPTY") and not o.hide_render:
            m = o.evaluated_get(dg).matrix_world
            state.append((tuple(m.translation), tuple(m.to_quaternion()), tuple(m.to_scale())))
    return state


def _state_diff(a, b):
    best = 0.0
    for (la, qa, sa), (lb, qb, sb) in zip(a, b):
        d = math.sqrt(sum((la[i] - lb[i]) ** 2 for i in range(3)))
        dot = max(-1.0, min(1.0, abs(sum(qa[i] * qb[i] for i in range(4)))))
        d += 0.25 * 2.0 * math.acos(dot)
        d += sum(abs(sa[i] - sb[i]) for i in range(3)) / 3.0
        best = max(best, d)
    return best


def _localize_clay_acting_map(acting_map: dict, blend_path: str, acting_path: str) -> dict:
    """Converte um mapa global do vídeo para o tempo local de cada cena Clay.
    Só atua quando existe timeline.json ao lado de contracts/ e a cena consta nele."""
    if acting_map.get("castFormat") not in ("clay_bonequinhos", "mixed_bonequinhos"):
        return acting_map
    candidates = [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(acting_path))), "timeline.json"),
                  os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(blend_path)))), "timeline.json")]
    timeline = next((c for c in candidates if os.path.isfile(c)), None)
    if not timeline:
        return acting_map
    with open(timeline, encoding="utf-8") as fh:
        tl = json.load(fh)
    shots = tl.get("shots") or []
    sid = os.path.splitext(os.path.basename(blend_path))[0]
    fps = float(tl.get("fps") or acting_map.get("fps") or 30)
    start = None
    acc = 0
    for sh in shots:
        n = int(sh.get("frames") or 0)
        if sh.get("id") == sid:
            start = acc / fps
            end = (acc + n) / fps
            break
        acc += n
    if start is None:
        return acting_map
    import copy
    import bpy
    local = copy.deepcopy(acting_map)
    roots = _subject_roots_v2(acting_map)
    beats = []
    for b in acting_map.get("beats", []):
        bs, be = float(b["tStart"]), float(b["tEnd"])
        if min(be, end) - max(bs, start) <= 0.001:
            continue
        nb = copy.deepcopy(b)
        nb["tStart"] = max(bs, start) - start
        nb["tEnd"] = min(be, end) - start
        for name, ent in (nb.get("motion") or {}).items():
            kept = []
            for act in ent.get("actions") or []:
                a0, a1 = max(float(act["tStart"]), start), min(float(act["tEnd"]), end)
                if a1 - a0 > 0.1:
                    act["tStart"], act["tEnd"] = a0 - start, a1 - start
                    kept.append(act)
            ent["actions"] = kept
        beats.append(nb)
    local["beats"] = beats

    needed = {name for b in beats for name, ent in (b.get("motion") or {}).items() if ent.get("actions")}
    # Sujeitos declarados no mapa global podem estar fora de uma cena específica.
    # Continua sendo erro se o sujeito tiver ações nesta cena e não existir nela.
    local["subjects"] = [sub for sub in local.get("subjects", [])
                         if sub.get("name") in roots or sub.get("name") in needed]
    local["_clayLocal"] = True
    return local


def check_mapped_motion_v2(acting_map: dict, fps: float) -> tuple:
    """schemaVersion 2.0: cada ação mapeada de um sujeito não humano precisa gerar movimento
    mensurável (posição, rotação ou escala/squash-stretch) dentro da sua janela. Não exige ossos humanos."""
    import bpy
    scene = bpy.context.scene
    errors, details = [], []
    roots = _subject_roots_v2(acting_map)
    for sub in acting_map.get("subjects", []):
        if sub.get("name") not in roots:
            errors.append(f"{sub.get('name')}: sujeito do acting-map v2 não encontrado na cena (nomeie a raiz com o nome do sujeito ou prefixo animal_/mascot_/obj_/explainer_/subj_)")
    for beat in acting_map.get("beats", []):
        for sname, ent in (beat.get("motion") or {}).items():
            root = roots.get(sname)
            if root is None or not isinstance(ent, dict):
                continue
            for i, act in enumerate(ent.get("actions") or []):
                try:
                    f0 = max(scene.frame_start, int(round(float(act["tStart"]) * fps)) + 1)
                    f1 = min(scene.frame_end, int(round(float(act["tEnd"]) * fps)) + 1)
                except (KeyError, TypeError, ValueError):
                    continue
                if f1 <= f0 or f0 > scene.frame_end or f1 < scene.frame_start:
                    continue
                scene.frame_set(f0)
                base = _subject_state(root)
                best = 0.0
                for f in range(f0 + 1, f1 + 1, 2):
                    scene.frame_set(f)
                    best = max(best, _state_diff(base, _subject_state(root)))
                ok = best >= MIN_MAPPED_ACTION_MOTION
                details.append({"subject": sname, "beat": beat.get("id"), "action": i, "technique": act.get("technique"),
                                "maxMotion": round(best, 4), "ok": ok})
                if not ok:
                    errors.append(f"{sname}/{beat.get('id')}: ação mapeada #{i} ({act.get('technique')}: {act.get('what')}) não aparece na cena (movimento {best:.4f} < {MIN_MAPPED_ACTION_MOTION})")
    return errors, details


def analyze_rendered_frames(renders_dir: str, fps: int = 30) -> dict:
    """Verifica movimento real diretamente nos frames PNG renderizados para pegar congelamentos pós-render."""
    import numpy as np

    shot_dirs = []
    if glob.glob(os.path.join(renders_dir, "*.png")):
        shot_dirs.append(renders_dir)
    else:
        for d in sorted(glob.glob(os.path.join(renders_dir, "*"))):
            if os.path.isdir(d) and glob.glob(os.path.join(d, "*.png")):
                shot_dirs.append(d)

    errors = []
    shots = []
    for sdir in shot_dirs:
        pngs = sorted(glob.glob(os.path.join(sdir, "*.png")))
        sname = os.path.basename(sdir.rstrip("/"))
        if len(pngs) < 10:
            continue
        step = max(1, int(round(fps * 0.5)))
        idxs = list(range(0, len(pngs), step))
        imgs = []
        for idx in idxs:
            raw = subprocess.run(
                ["ffmpeg", "-nostdin", "-v", "error", "-i", pngs[idx], "-vf", "scale=160:284,format=gray", "-f", "rawvideo", "-"],
                capture_output=True, check=True,
            ).stdout
            if len(raw) == 160 * 284:
                imgs.append(np.frombuffer(raw, dtype=np.uint8).astype(np.float32))
        mads = [float(np.mean(np.abs(imgs[i] - imgs[i - 1]))) for i in range(1, len(imgs))]
        mean_mad = round(sum(mads) / max(1, len(mads)), 3)
        max_freeze_sec = 0.0
        cur_f = 0.0
        for m in mads:
            if m < MIN_RENDER_WINDOW_MAD:
                cur_f += 0.5
                max_freeze_sec = max(max_freeze_sec, cur_f)
            else:
                cur_f = 0.0
        shots.append({"shot": sname, "frames": len(pngs), "meanMAD": mean_mad, "maxFreezeSec": round(max_freeze_sec, 1)})
        if max_freeze_sec >= 3.0:
            errors.append(f"render/{sname}: frames renderizados congelados por {max_freeze_sec:.1f}s (MAD < {MIN_RENDER_WINDOW_MAD})")
    return {"ok": len(errors) == 0, "shots": shots, "errors": errors}


def main():
    argv = sys.argv[1:]
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]

    ap = argparse.ArgumentParser(description="QA automático de atuação natural/contida, limites articulares e grounding 3D")
    ap.add_argument("--scenes-dir", help="Diretório com .blend das cenas")
    ap.add_argument("--blend", help="Arquivo .blend único")
    ap.add_argument("--acting-map", help="Caminho para contracts/acting-map.json (habilita checagem rígida de ouvinte)")
    ap.add_argument("--renders-dir", help="Diretório com frames PNG renderizados para checar movimento real")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--out", help="Caminho do relatório JSON de saída")
    ap.add_argument("--step", type=int, default=4, help="Passo de amostragem de frames")
    ap.add_argument("--verify", help="Valida relatório JSON já existente")
    args = ap.parse_args(argv)

    if args.verify:
        if not os.path.isfile(args.verify):
            print(f"FAIL: relatório inexistente: {args.verify}")
            sys.exit(1)
        data = json.load(open(args.verify, encoding="utf-8"))
        errs = data.get("errors", [])
        if not data.get("ok") or errs or not data.get("shots"):
            print("FAIL acting-grounding:")
            for e in errs:
                print(f"  - {e}")
            sys.exit(1)
        print(f"OK acting-grounding: {len(data['shots'])} cenas aprovadas")
        sys.exit(0)

    acting_map = None
    if args.acting_map:
        acting_map = json.load(open(args.acting_map, encoding="utf-8"))

    blends = []
    if args.blend:
        blends = [args.blend]
    elif args.scenes_dir:
        blends = sorted(glob.glob(os.path.join(args.scenes_dir, "*.blend")))

    report = {"ok": True, "shots": [], "renderedFrames": None, "errors": []}
    for bp in blends:
        if os.path.basename(bp).startswith("s_cover"):
            continue
        res = analyze_blend(bp, step=args.step, acting_map=acting_map)
        report["shots"].append(res)
        report["errors"].extend(res["errors"])

    if acting_map and blends:
        import bpy
        is_v2 = str(acting_map.get("schemaVersion")) == "2.0"
        for bp in blends:
            if os.path.basename(bp).startswith("s_cover"):
                continue
            bpy.ops.wm.open_mainfile(filepath=bp)
            if is_v2:
                scene_map = _localize_clay_acting_map(acting_map, bp, args.acting_map)
                g_err, g_det = check_mapped_motion_v2(scene_map, float(bpy.context.scene.render.fps or args.fps))
            else:
                g_err, g_det = check_mapped_gestures(acting_map, float(bpy.context.scene.render.fps or args.fps))
            report.setdefault("mappedGestures", {})[os.path.basename(bp)] = g_det
            report["errors"].extend(g_err)

    # Regra 2.0.8: audita seres vivos nas cenas novas com mapa esquelético/cobertura narrativa.
    if acting_map and blends and (
        "narrationCoverage" in acting_map
        or any(isinstance(x, dict) and (x.get("motionStyle") == "skeletal_rig" or x.get("armature"))
               for x in (acting_map.get("subjects") or []) + (acting_map.get("characters") or []))
    ):
        import bpy
        for bp in blends:
            if os.path.basename(bp).startswith(("s_cover", "cover")):
                continue
            bpy.ops.wm.open_mainfile(filepath=bp)
            report["errors"].extend(
                f"{os.path.basename(bp)}: {e}" for e in audit_skeletal_living_beings(bpy.context.scene)
            )

    if args.renders_dir:
        rrep = analyze_rendered_frames(args.renders_dir, fps=args.fps)
        report["renderedFrames"] = rrep
        report["errors"].extend(rrep["errors"])

    if not blends and not args.renders_dir:
        print("ERRO: informe --scenes-dir, --blend, --renders-dir ou --verify", file=sys.stderr)
        sys.exit(2)

    report["ok"] = len(report["errors"]) == 0
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(report, fh, ensure_ascii=False, indent=2)

    if report["ok"]:
        print(f"OK acting-grounding: {len(report['shots'])} cenas .blend aprovadas")
        sys.exit(0)
    else:
        print(f"FAIL acting-grounding ({len(report['errors'])} erros):")
        for e in report["errors"]:
            print(f"  - {e}")
        sys.exit(1)




def _count_action_fcurves(obj):
    ad = getattr(obj, "animation_data", None)
    if not ad or not ad.action:
        return 0, 0
    try:
        fcs = list(ad.action.fcurves)
    except AttributeError:
        fcs = []
        for layer in getattr(ad.action, "layers", []):
            for strip in layer.strips:
                for bag in getattr(strip, "channelbags", []):
                    fcs.extend(bag.fcurves)
    pose_n = sum(1 for fc in fcs if fc.data_path.startswith("pose.bones["))
    obj_n = sum(1 for fc in fcs if not fc.data_path.startswith("pose.bones["))
    return pose_n, obj_n


def audit_skeletal_living_beings(scene):
    """Regra 2.0.8: verifica se todo ser vivo na cena tem Armature e keyframes em pose.bones."""
    from pathlib import Path
    repo_root = str(Path(__file__).resolve().parents[1])
    if repo_root not in sys.path:
        sys.path.insert(0, repo_root)
    from tsf.skeletal_coverage import check_skeletal_scene_report
    all_objs = list(scene.objects)
    reports = []
    seen = set()
    for obj in all_objs:
        if obj.hide_render:
            continue
        is_marked = bool(obj.get("living_being") or obj.get("clay_bonequinho") or obj.get("skeletal_rig"))
        low = obj.name.lower()
        looks_living = is_marked or any(low.startswith(pref) for pref in ("char_", "pacoca", "dog", "cat", "bia"))
        if not looks_living:
            continue
        if obj.type != "ARMATURE":
            if obj.parent is not None:
                continue
            arms = [o for o in all_objs if o.type == "ARMATURE" and _has_ancestor(o, obj)]
            if arms:
                continue
        if obj.name in seen:
            continue
        seen.add(obj.name)
        has_arm = (obj.type == "ARMATURE")
        bone_count = len(obj.pose.bones) if has_arm else 0
        pose_kf, obj_kf = _count_action_fcurves(obj)
        reports.append({
            "name": obj.name,
            "is_living": True,
            "has_armature": has_arm,
            "bone_count": bone_count,
            "pose_bone_keyframes": pose_kf,
            "object_keyframes": obj_kf,
        })
    return check_skeletal_scene_report(reports)


if __name__ == "__main__":
    main()
