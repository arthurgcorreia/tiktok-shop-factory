"""Regra 2.0.8 (01/01/2027, 22:47 BRT): animação esquelética em todo ser vivo
e cobertura visual obrigatória de tudo que é dito na narração.

Origem: Arthur descartou probiotico-brightpet-caes-3d-v1 (outro, animacao-travada)
porque a animação estava robótica, sem animação esquelética nos seres vivos, e
a narração falava que o cachorro lambia a pata sem nunca mostrar o cachorro
lambendo a pata no vídeo.
"""
from __future__ import annotations

import json
import os
import re
from typing import Any, Dict, Iterable, List

LIVING_SUBJECT_KINDS = {"clay_bonequinho", "animal"}
ALLOWED_LIVING_MOTION_STYLES = {"skeletal_rig"}
FORBIDDEN_LIVING_TECHNIQUES = {"object_transform"}
MIN_LIVING_BONES = 4
GENERIC_SHOWS_RE = re.compile(
    r"^(?:cena|plano|shot|personagem|cachorro|bonequinho|nada|generico|genérico|teste|ok)$",
    re.IGNORECASE,
)


def check_skeletal_living_beings_map(data: Dict[str, Any]) -> List[str]:
    """Valida que todo ser vivo no acting-map.json usa animação esquelética (Armature + bones)."""
    errors: List[str] = []
    if not isinstance(data, dict):
        return errors
    subjects = data.get("subjects")
    if not isinstance(subjects, list):
        return errors

    living_names: set[str] = set()
    for idx, sub in enumerate(subjects):
        if not isinstance(sub, dict):
            continue
        name = str(sub.get("name") or f"subjects[{idx}]").strip()
        kind = str(sub.get("subjectKind") or "").strip()
        if kind not in LIVING_SUBJECT_KINDS:
            continue
        living_names.add(name)
        ms = str(sub.get("motionStyle") or "").strip()
        if ms not in ALLOWED_LIVING_MOTION_STYLES:
            errors.append(
                f"2.0.8 subjects[{name}]: ser vivo ({kind}) exige motionStyle='skeletal_rig' "
                f"(animação esquelética via Armature/bones; recebido: '{ms}')"
            )
        has_arm_flag = sub.get("armature") is True or sub.get("skeletalRig") is True
        bones = sub.get("bones")
        has_bones_list = isinstance(bones, list) and len(bones) >= MIN_LIVING_BONES
        rig_name = str(sub.get("rig") or sub.get("componentId") or "").strip().lower()
        has_known_rig = rig_name in ("char_clay_bonequinho_v1", "char_clay_dog_rigged_v1") or "rig" in rig_name or "armature" in rig_name
        if not (has_arm_flag or has_bones_list or has_known_rig):
            errors.append(
                f"2.0.8 subjects[{name}]: ser vivo precisa declarar armature=true, rig esquelético ou lista de >= {MIN_LIVING_BONES} bones"
            )

    beats = data.get("beats")
    if not isinstance(beats, list) or not living_names:
        return errors
    for b_idx, beat in enumerate(beats):
        if not isinstance(beat, dict):
            continue
        bid = str(beat.get("id") or f"beat_{b_idx}")
        motion = beat.get("motion")
        if not isinstance(motion, dict):
            continue
        for name in living_names:
            ent = motion.get(name)
            if not isinstance(ent, dict):
                continue
            acts = ent.get("actions")
            if not isinstance(acts, list):
                continue
            for a_idx, act in enumerate(acts):
                if not isinstance(act, dict):
                    continue
                tech = str(act.get("technique") or "").strip()
                if tech in FORBIDDEN_LIVING_TECHNIQUES:
                    errors.append(
                        f"2.0.8 beat '{bid}'/{name}/actions[{a_idx}]: technique 'object_transform' "
                        f"é proibida para ser vivo (use 'skeletal_rig' via pose.bones)"
                    )
    return errors


def check_narration_coverage(data: Dict[str, Any]) -> List[str]:
    """Valida que tudo o que a narração diz está mapeado a um beat que mostra a ação na tela."""
    errors: List[str] = []
    if not isinstance(data, dict):
        return errors
    beats = data.get("beats")
    if not isinstance(beats, list) or not beats:
        return errors

    beat_ids: set[str] = set()
    for b_idx, beat in enumerate(beats):
        if not isinstance(beat, dict):
            continue
        bid = str(beat.get("id") or f"beat_{b_idx}").strip()
        beat_ids.add(bid)
        shows = beat.get("shows")
        if isinstance(shows, str):
            val = shows.strip()
            if len(val) < 6 or GENERIC_SHOWS_RE.match(val):
                errors.append(
                    f"2.0.8 beat '{bid}': campo 'shows' obrigatório e descritivo (>= 6 chars) "
                    f"mostrando o que a narração diz na tela"
                )
        elif isinstance(shows, list):
            valid = [str(x).strip() for x in shows if isinstance(x, str) and len(str(x).strip()) >= 6 and not GENERIC_SHOWS_RE.match(str(x).strip())]
            if not valid:
                errors.append(
                    f"2.0.8 beat '{bid}': campo 'shows' precisa listar ao menos 1 ação/objeto visível (>= 6 chars)"
                )
        else:
            errors.append(
                f"2.0.8 beat '{bid}': campo 'shows' ausente (descreva o que é mostrado na animação para cobrir a narração)"
            )

    cov = data.get("narrationCoverage")
    if not isinstance(cov, list) or not cov:
        errors.append(
            "2.0.8 narrationCoverage: lista obrigatória mapeando cada frase/ação da narração ao beatId que a mostra na tela"
        )
        return errors

    covered_beats: set[str] = set()
    for idx, item in enumerate(cov):
        pre = f"2.0.8 narrationCoverage[{idx}]"
        if not isinstance(item, dict):
            errors.append(f"{pre}: deve ser objeto {{phrase, beatId, visualAction}}")
            continue
        phrase = str(item.get("phrase") or "").strip()
        bid = str(item.get("beatId") or "").strip()
        vis = str(item.get("visualAction") or "").strip()
        if len(phrase) < 4:
            errors.append(f"{pre}: 'phrase' obrigatório (>= 4 chars)")
        if not bid or bid not in beat_ids:
            errors.append(f"{pre}: beatId '{bid}' não existe em beats[] (toda ação narrada precisa de um beat visual)")
        else:
            covered_beats.add(bid)
        if len(vis) < 6 or GENERIC_SHOWS_RE.match(vis):
            errors.append(f"{pre}: 'visualAction' obrigatório (>= 6 chars) descrevendo como a animação mostra a frase")

    # Se um beat declara 'narration' ou 'line', exige cobertura em narrationCoverage
    for b_idx, beat in enumerate(beats):
        if not isinstance(beat, dict):
            continue
        bid = str(beat.get("id") or f"beat_{b_idx}").strip()
        narr = str(beat.get("narration") or beat.get("line") or "").strip()
        if narr and bid not in covered_beats:
            errors.append(
                f"2.0.8 beat '{bid}': narração '{narr[:48]}' sem entrada correspondente em narrationCoverage[]"
            )
    return errors


def check_skeletal_scene_report(scene_characters: Iterable[Dict[str, Any]]) -> List[str]:
    """Auditoria de cena Blender (.blend): falha se um ser vivo não tiver Armature
    ou se só tiver keyframes em nível de objeto (sem keyframes em pose.bones).

    Cada item em scene_characters:
      {
        "name": str,
        "is_living": bool,
        "has_armature": bool,
        "bone_count": int,
        "pose_bone_keyframes": int,
        "object_keyframes": int,
      }
    """
    errors: List[str] = []
    for ch in scene_characters:
        if not isinstance(ch, dict) or not ch.get("is_living", True):
            continue
        name = str(ch.get("name") or "personagem")
        has_arm = bool(ch.get("has_armature"))
        bone_count = int(ch.get("bone_count") or 0)
        pose_kf = int(ch.get("pose_bone_keyframes") or 0)
        obj_kf = int(ch.get("object_keyframes") or 0)
        if not has_arm or bone_count < MIN_LIVING_BONES:
            errors.append(
                f"2.0.8 cena/{name}: ser vivo sem Armature esquelética válida "
                f"(has_armature={has_arm}, bones={bone_count} < {MIN_LIVING_BONES})"
            )
        elif pose_kf <= 0:
            errors.append(
                f"2.0.8 cena/{name}: ser vivo sem keyframes em pose.bones "
                f"(pose_bone_keyframes=0, object_keyframes={obj_kf}) — animação rígida em nível de objeto é proibida"
            )
    return errors


def is_before_208(repo: str, slug: str) -> bool:
    """Entregas anteriores à regra 2.0.8 permanecem válidas no histórico."""
    for fname in ("deliveries_before_variety_cta_20270101.json", "deliveries_before_feedback_20270101.json"):
        p = os.path.join(repo, "config", fname)
        if os.path.isfile(p):
            try:
                data = json.loads(open(p, encoding="utf-8").read())
                items = data.get("slugs") if isinstance(data, dict) else data
                if isinstance(items, list) and slug in items:
                    return True
            except Exception:
                pass
    return False
