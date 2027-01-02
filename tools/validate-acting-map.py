#!/usr/bin/env python3
"""Validador obrigatório do mapa de atuação (contracts/acting-map.json).

Bloqueia produção 3D caso o planejamento isolado de atuação não exista ou viole
as regras de atuação natural, contida e motivada (speaker vs listener).

Uso:
  python3 tools/validate-acting-map.py work/<slug>/contracts/acting-map.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
REPO_ROOT = str(Path(__file__).resolve().parents[1])
from typing import Any, Dict, List

CALM_REST_PRESETS = {
    "rest_lap",
    "rest_relaxed",
    "rest_crossed",
    "rest_lean_back",
}

SPEAKER_GESTURE_PRESETS = CALM_REST_PRESETS | {
    "gesture_calm_open",
    "gesture_point_down",
    "gesture_palm_up_shrug",
    "gesture_disbelief_one_hand",
    "gesture_plead_both_hands",
    "gesture_dismiss_wave",
}

BANNED_GENERIC_WORDS = {
    "random", "aleatorio", "aleatório", "generic", "genérico", "generico",
    "always_moving", "sempre_mexendo", "loop", "seizure", "convulsao",
    "roast_indignant_a", "defensive_react_b", "arguing_expressive",
}

VALID_EXPRESSIONS = {
    "neutral", "warm_flirty", "happy", "smug_proud",
    "shocked", "indignant_roast", "awkward_plead", "listening", "skeptical",
}


def _has_banned(text: Any) -> bool:
    if not isinstance(text, str):
        return False
    low = text.strip().lower()
    return any(w in low for w in BANNED_GENERIC_WORDS)


def validate_acting_map(data: Dict[str, Any]) -> List[str]:
    errors: List[str] = []
    if not isinstance(data, dict):
        return ["acting-map.json deve ser um objeto JSON"]

    if data.get("schemaVersion") != "1.0":
        errors.append("schemaVersion deve ser '1.0'")
    if not str(data.get("slug") or "").strip():
        errors.append("slug ausente")
    fps = data.get("fps")
    if not isinstance(fps, int) or not (24 <= fps <= 60):
        errors.append("fps deve ser inteiro entre 24 e 60")

    iso = data.get("isolatedPlanningContext")
    if not isinstance(iso, dict) or iso.get("isolated") is not True:
        errors.append("isolatedPlanningContext.isolated deve ser true (etapa de planejamento em contexto limpo/isolado obrigatória)")
    else:
        inputs = iso.get("inputsUsed")
        if not isinstance(inputs, list) or len(inputs) < 2:
            errors.append("isolatedPlanningContext.inputsUsed deve listar ao menos roteiro + personagens/staging")
        if len(str(iso.get("notes") or "").strip()) < 10:
            errors.append("isolatedPlanningContext.notes deve descrever brevemente o contexto isolado")

    chars = data.get("characters")
    if not isinstance(chars, list) or len(chars) < 1:
        errors.append("characters deve listar pelo menos 1 personagem")
        char_names: List[str] = []
    else:
        char_names = []
        for idx, c in enumerate(chars):
            if not isinstance(c, dict) or not c.get("name"):
                errors.append(f"characters[{idx}]: name obrigatório")
                continue
            char_names.append(str(c["name"]))
            rp = str(c.get("defaultRestPose") or "")
            if rp not in CALM_REST_PRESETS:
                errors.append(f"characters[{c['name']}]: defaultRestPose '{rp}' inválido (use um de {sorted(CALM_REST_PRESETS)})")

    staging = data.get("staging")
    if not isinstance(staging, dict):
        errors.append("staging ausente")
    else:
        spacing = staging.get("minCharacterSpacingMeters")
        if len(char_names) >= 2 and (not isinstance(spacing, (int, float)) or spacing < 0.85):
            errors.append(f"staging.minCharacterSpacingMeters deve ser >= 0.85m para evitar colisão de mãos/braços (recebido: {spacing})")
        if not isinstance(staging.get("floorZ"), (int, float)):
            errors.append("staging.floorZ numérico obrigatório para grounding")

    beats = data.get("beats")
    if not isinstance(beats, list) or len(beats) < 1:
        errors.append("beats deve conter ao menos 1 beat/fala")
        return errors

    for b_idx, beat in enumerate(beats):
        bid = beat.get("id") or f"beat_{b_idx}"
        t_start = beat.get("tStart")
        t_end = beat.get("tEnd")
        if not isinstance(t_start, (int, float)) or not isinstance(t_end, (int, float)) or t_end <= t_start:
            errors.append(f"beat '{bid}': tStart/tEnd inválidos ({t_start}..{t_end})")
            continue
        acting = beat.get("acting")
        if not isinstance(acting, dict):
            errors.append(f"beat '{bid}': campo 'acting' obrigatório")
            continue

        # Every character on screen must be mapped in every beat (speaker AND listeners!)
        for cname in char_names:
            if cname not in acting:
                errors.append(f"beat '{bid}': falta mapeamento de atuação para '{cname}' (todos os personagens em cena, falante e ouvintes, devem ser mapeados)")

        for cname, entry in acting.items():
            prefix = f"beat '{bid}'/{cname}"
            if not isinstance(entry, dict):
                errors.append(f"{prefix}: entrada deve ser objeto")
                continue
            role = entry.get("role")
            if role not in ("speaker", "listener"):
                errors.append(f"{prefix}: role deve ser 'speaker' ou 'listener'")
            for req_str in ("emotion", "intent", "why"):
                val = str(entry.get(req_str) or "").strip()
                if len(val) < 3:
                    errors.append(f"{prefix}: '{req_str}' vazio ou curto demais")
                elif _has_banned(val):
                    errors.append(f"{prefix}: '{req_str}' usa termo genérico/banido ('{val}')")

            # Gaze
            gaze = entry.get("gaze")
            if not isinstance(gaze, dict) or not str(gaze.get("target") or "").strip() or len(str(gaze.get("why") or "").strip()) < 4:
                errors.append(f"{prefix}: gaze incompleto (target, startSec, endSec, why obrigatórios)")
            elif not isinstance(gaze.get("startSec"), (int, float)) or not isinstance(gaze.get("endSec"), (int, float)) or gaze["endSec"] <= gaze["startSec"]:
                errors.append(f"{prefix}: gaze startSec/endSec inválidos")

            # Face
            face = entry.get("face")
            if not isinstance(face, dict):
                errors.append(f"{prefix}: face obrigatório")
            else:
                expr = str(face.get("expression") or "")
                if expr not in VALID_EXPRESSIONS:
                    errors.append(f"{prefix}: face.expression '{expr}' inválida (use {sorted(VALID_EXPRESSIONS)})")
                if len(str(face.get("why") or "").strip()) < 4:
                    errors.append(f"{prefix}: face.why obrigatório")

            # Head
            head = entry.get("head")
            if not isinstance(head, dict):
                errors.append(f"{prefix}: head obrigatório")
            else:
                hy = head.get("yawDeg", 0)
                hp = head.get("pitchDeg", 0)
                if not isinstance(hy, (int, float)) or abs(hy) > 40:
                    errors.append(f"{prefix}: head.yawDeg fora do limite [-40, 40]")
                if not isinstance(hp, (int, float)) or abs(hp) > 25:
                    errors.append(f"{prefix}: head.pitchDeg fora do limite [-25, 25]")
                if len(str(head.get("why") or "").strip()) < 4:
                    errors.append(f"{prefix}: head.why obrigatório")

            # Torso
            torso = entry.get("torso")
            if not isinstance(torso, dict) or len(str(torso.get("why") or "").strip()) < 4:
                errors.append(f"{prefix}: torso incompleto (action, leanDeg, yawDeg, why obrigatórios)")

            # Arms (strict restraint check!)
            arms = entry.get("arms")
            if not isinstance(arms, dict):
                errors.append(f"{prefix}: arms obrigatório")
            else:
                rp = str(arms.get("restPose") or "")
                gp = str(arms.get("gesturePreset") or "")
                eb = arms.get("emphasisBeats") or []
                if rp not in CALM_REST_PRESETS:
                    errors.append(f"{prefix}: arms.restPose '{rp}' deve ser uma pose calma ({sorted(CALM_REST_PRESETS)})")
                if _has_banned(gp):
                    errors.append(f"{prefix}: arms.gesturePreset '{gp}' é agressivo/banido")
                if role == "listener":
                    if gp not in CALM_REST_PRESETS:
                        errors.append(f"{prefix}: ouvinte (listener) deve manter braços em repouso calmo ({sorted(CALM_REST_PRESETS)}), não '{gp}'")
                    if isinstance(eb, list) and len(eb) > 0:
                        errors.append(f"{prefix}: ouvinte (listener) não pode ter emphasisBeats de braço ativos (mantenha braços calmos; reaja com olhar/rosto/cabeça)")
                else:
                    if gp not in SPEAKER_GESTURE_PRESETS:
                        errors.append(f"{prefix}: arms.gesturePreset '{gp}' desconhecido (use {sorted(SPEAKER_GESTURE_PRESETS)})")
                    if isinstance(eb, list):
                        if len(eb) > 3:
                            errors.append(f"{prefix}: speaker tem {len(eb)} emphasisBeats no mesmo beat (máx. 3 para evitar agitação excessiva)")
                        for eidx, emp in enumerate(eb):
                            if not isinstance(emp, dict):
                                errors.append(f"{prefix}: emphasisBeats[{eidx}] inválido")
                                continue
                            ep = str(emp.get("preset") or "")
                            if ep not in SPEAKER_GESTURE_PRESETS:
                                errors.append(f"{prefix}: emphasisBeats[{eidx}].preset '{ep}' desconhecido")
                            es, ea, ee = emp.get("tStart"), emp.get("tApex"), emp.get("tEnd")
                            if not all(isinstance(x, (int, float)) for x in (es, ea, ee)) or not (es < ea < ee):
                                errors.append(f"{prefix}: emphasisBeats[{eidx}] precisa de tStart < tApex < tEnd")
                            elif (ee - es) < 0.55:
                                errors.append(f"{prefix}: emphasisBeats[{eidx}] rápido demais ({ee - es:.2f}s < 0.55s; risco de movimento brusco/convulsivo)")
                            if len(str(emp.get("why") or "").strip()) < 4:
                                errors.append(f"{prefix}: emphasisBeats[{eidx}].why obrigatório")
                if len(str(arms.get("why") or "").strip()) < 4:
                    errors.append(f"{prefix}: arms.why obrigatório")

            # Hands
            hands = entry.get("hands")
            if not isinstance(hands, dict) or len(str(hands.get("why") or "").strip()) < 4:
                errors.append(f"{prefix}: hands incompleto (action, curl, why obrigatórios)")

    return errors


# ---------------------------------------------------------------------------
# schemaVersion 2.0 — mapa de movimento para sujeitos NÃO humanos
# (desde 30/12/2026, 14:40 BRT, decisão do Arthur: sem humanos atuando no 3D)
# ---------------------------------------------------------------------------
import os as _os
import re as _re

NONHUMAN_KINDS = {"clay_bonequinho", "animal", "object", "mascot", "explainer_element", "narrator_voice"}
MOTION_STYLES = {"skeletal_rig", "simple_rig", "object_transform", "physics", "squash_stretch", "transformation", "camera_driven", "particles_fx"}
CAST_FORMATS_V2 = {"clay_bonequinhos", "mixed_bonequinhos", "stylized_animals", "expressive_objects", "mascots", "explainer_3d", "mixed_nonhuman"}
V2_ROLES = {"speaker", "listener", "narrated", "reactor", "environment"}
V2_TECHNIQUES = {"skeletal_rig", "camera", "physics", "squash_stretch", "simple_rig", "transformation", "object_transform", "idle_breath", "facial_simple", "particles_fx"}
RETIRED_HUMAN_RE = _re.compile(
    r"rocketbox|studio_human|stylized_human|cloudrig|rig[-_ ]?snow|rig[-_ ]?rain|\bsnow\b|\brain\b|mocap|rhubarb|bip01|"
    r"character_v2|man-rigged|human-muscles-rigged|grab3d",
    _re.IGNORECASE,
)
MAX_SPEAKER_ACTIONS = 3
MAX_LISTENER_ACTIONS = 1
MIN_ACTION_SEC = 0.35
VALID_CAMERA_EFFECTS = {
    "slow_push_in", "zoom_punch", "focus_rack", "pan_truck",
    "orbit_subtle", "handheld_drift", "whip_transition",
    "dolly_out_reveal", "tilt_reveal",
}
VALID_CAMERA_EASINGS = {
    "ease_in_out", "ease_out", "ease_in", "smoothstep",
    "cubic_out", "linear_gentle", "punch_out",
}
BANNED_STATIC_CAMERA_WORDS = {
    "static", "locked", "none", "parada", "travada", "estatica", "estática", "fixa", "frozen", "still",
}
MIN_CAMERA_SEC = 0.30


def _is_delivered(path: str) -> bool:
    return "deliveries" in _os.path.abspath(path).replace("\\", "/").split("/")


def validate_motion_map_v2(data: Dict[str, Any], require_camera: bool = True) -> List[str]:
    errors: List[str] = []
    if not str(data.get("slug") or "").strip():
        errors.append("slug ausente")
    fps = data.get("fps")
    if not isinstance(fps, int) or not (24 <= fps <= 60):
        errors.append("fps deve ser inteiro entre 24 e 60")
    if data.get("castFormat") not in CAST_FORMATS_V2:
        errors.append(f"castFormat deve ser um de {sorted(CAST_FORMATS_V2)} (elenco padrão: bonequinhos simples de massinha)")
    iso = data.get("isolatedPlanningContext")
    if not isinstance(iso, dict) or iso.get("isolated") is not True:
        errors.append("isolatedPlanningContext.isolated deve ser true (etapa de planejamento em contexto limpo/isolado obrigatória)")
    else:
        inputs = iso.get("inputsUsed")
        if not isinstance(inputs, list) or len(inputs) < 2:
            errors.append("isolatedPlanningContext.inputsUsed deve listar ao menos roteiro + sujeitos/staging")
        if len(str(iso.get("notes") or "").strip()) < 10:
            errors.append("isolatedPlanningContext.notes deve descrever brevemente o contexto isolado")

    subs = data.get("subjects")
    names: List[str] = []
    if not isinstance(subs, list) or not subs:
        errors.append("subjects deve listar pelo menos 1 sujeito não humano (animal, objeto, mascote ou elemento explicativo)")
    else:
        for idx, c in enumerate(subs):
            if not isinstance(c, dict) or not str(c.get("name") or "").strip():
                errors.append(f"subjects[{idx}]: name obrigatório")
                continue
            names.append(str(c["name"]))
            if c.get("subjectKind") not in NONHUMAN_KINDS:
                errors.append(f"subjects[{c['name']}]: subjectKind '{c.get('subjectKind')}' inválido (use {sorted(NONHUMAN_KINDS)}; humanos atuando aposentados)")
            if c.get("motionStyle") not in MOTION_STYLES:
                errors.append(f"subjects[{c['name']}]: motionStyle '{c.get('motionStyle')}' inválido (use {sorted(MOTION_STYLES)})")
            m = RETIRED_HUMAN_RE.search(json.dumps(c, ensure_ascii=False))
            if m:
                errors.append(f"subjects[{c['name']}]: referência a humano atuando aposentado ({m.group(0)})")

    staging = data.get("staging")
    if not isinstance(staging, dict):
        errors.append("staging ausente")
    elif not isinstance(staging.get("floorZ"), (int, float)):
        errors.append("staging.floorZ numérico obrigatório para grounding")

    beats = data.get("beats")
    if not isinstance(beats, list) or not beats:
        errors.append("beats deve conter ao menos 1 beat/fala")
        return errors
    for b_idx, beat in enumerate(beats):
        bid = beat.get("id") or f"beat_{b_idx}"
        ts, te = beat.get("tStart"), beat.get("tEnd")
        if not isinstance(ts, (int, float)) or not isinstance(te, (int, float)) or te <= ts:
            errors.append(f"beat '{bid}': tStart/tEnd inválidos ({ts}..{te})")
            continue
        if require_camera:
            cam = beat.get("camera")
            if not isinstance(cam, dict):
                errors.append(f"beat '{bid}': campo 'camera' obrigatório (efeito de câmera planejado; câmera parada/travada é proibida desde 01/01/2027)")
            else:
                if cam.get("static") is True or cam.get("locked") is True:
                    errors.append(f"beat '{bid}'/camera: câmera estática/travada é proibida")
                eff = str(cam.get("effect") or "").strip().lower()
                if not eff or eff in BANNED_STATIC_CAMERA_WORDS or eff not in VALID_CAMERA_EFFECTS:
                    errors.append(f"beat '{bid}'/camera: effect '{cam.get('effect')}' inválido ou estático (use {sorted(VALID_CAMERA_EFFECTS)})")
                tgt = str(cam.get("target") or "").strip()
                if len(tgt) < 2:
                    errors.append(f"beat '{bid}'/camera: target obrigatório (quem ou o que a câmera foca)")
                purp = str(cam.get("purpose") or cam.get("why") or "").strip()
                if len(purp) < 4:
                    errors.append(f"beat '{bid}'/camera: purpose obrigatório (motivo do efeito de câmera)")
                elif _has_banned(purp):
                    errors.append(f"beat '{bid}'/camera: purpose usa termo genérico/banido ('{purp}')")
                eas = str(cam.get("easing") or "").strip()
                if eas not in VALID_CAMERA_EASINGS:
                    errors.append(f"beat '{bid}'/camera: easing '{eas}' inválido (use {sorted(VALID_CAMERA_EASINGS)})")
                c0, c1 = cam.get("tStart"), cam.get("tEnd")
                if not isinstance(c0, (int, float)) or not isinstance(c1, (int, float)) or c1 <= c0:
                    errors.append(f"beat '{bid}'/camera: tStart/tEnd inválidos ({c0}..{c1})")
                elif (c1 - c0) < MIN_CAMERA_SEC:
                    errors.append(f"beat '{bid}'/camera: duração do efeito curta demais ({c1 - c0:.2f}s < {MIN_CAMERA_SEC}s)")
                elif c0 < ts - 0.05 or c1 > te + 0.05:
                    errors.append(f"beat '{bid}'/camera: efeito fora do intervalo do beat ({ts}..{te})")
                inten = cam.get("intensity")
                if inten is not None and (not isinstance(inten, (int, float)) or not (0.35 <= float(inten) <= 1.8)):
                    errors.append(f"beat '{bid}'/camera: intensity fora do limite [0.35, 1.8] ({inten})")
        motion = beat.get("motion")
        if not isinstance(motion, dict):
            errors.append(f"beat '{bid}': campo 'motion' obrigatório (schemaVersion 2.0)")
            continue
        for n in names:
            if n not in motion:
                errors.append(f"beat '{bid}': falta mapeamento de movimento para '{n}' (todo sujeito em cena, inclusive quem não fala, deve ser mapeado)")
        for n, ent in motion.items():
            pre = f"beat '{bid}'/{n}"
            if not isinstance(ent, dict):
                errors.append(f"{pre}: entrada deve ser objeto")
                continue
            role = ent.get("role")
            if role not in V2_ROLES:
                errors.append(f"{pre}: role deve ser um de {sorted(V2_ROLES)}")
            for k in ("emotion", "intent", "why"):
                v = str(ent.get(k) or "").strip()
                if len(v) < 3:
                    errors.append(f"{pre}: '{k}' vazio ou curto demais")
                elif _has_banned(v):
                    errors.append(f"{pre}: '{k}' usa termo genérico/banido ('{v}')")
            att = ent.get("attention")
            if att is not None and (not isinstance(att, dict) or not str(att.get("target") or "").strip()):
                errors.append(f"{pre}: attention.target obrigatório quando attention é informado")
            acts = ent.get("actions")
            if not isinstance(acts, list):
                errors.append(f"{pre}: actions deve ser lista (pode ser vazia só para repouso/ambiente justificado em 'why')")
                continue
            if role == "speaker" and not acts:
                errors.append(f"{pre}: quem conduz a fala (speaker) precisa de ao menos 1 ação motivada")
            limit = MAX_LISTENER_ACTIONS if role in ("listener", "reactor") else MAX_SPEAKER_ACTIONS
            if role == "environment":
                limit = MAX_SPEAKER_ACTIONS
            if len(acts) > limit:
                errors.append(f"{pre}: {len(acts)} ações no mesmo beat (máx. {limit} para role '{role}'; movimento com propósito, sem agitação constante)")
            for i, a in enumerate(acts):
                ap = f"{pre}/actions[{i}]"
                if not isinstance(a, dict):
                    errors.append(f"{ap}: inválida")
                    continue
                if a.get("technique") not in V2_TECHNIQUES:
                    errors.append(f"{ap}: technique '{a.get('technique')}' inválida (use {sorted(V2_TECHNIQUES)})")
                if len(str(a.get("what") or "").strip()) < 4:
                    errors.append(f"{ap}: 'what' obrigatório (o que se move e como)")
                if len(str(a.get("why") or "").strip()) < 4:
                    errors.append(f"{ap}: 'why' obrigatório (motivação da ação)")
                if _has_banned(a.get("what")):
                    errors.append(f"{ap}: 'what' usa termo genérico/banido")
                a0, a1 = a.get("tStart"), a.get("tEnd")
                if not isinstance(a0, (int, float)) or not isinstance(a1, (int, float)) or a1 <= a0:
                    errors.append(f"{ap}: tStart/tEnd inválidos")
                elif (a1 - a0) < MIN_ACTION_SEC:
                    errors.append(f"{ap}: ação rápida demais ({a1 - a0:.2f}s < {MIN_ACTION_SEC}s; risco de movimento brusco/tremido)")
                elif a0 < ts - 0.05 or a1 > te + 0.05:
                    errors.append(f"{ap}: ação fora do intervalo do beat ({ts}..{te})")
    if require_camera:
        if REPO_ROOT not in sys.path:
            sys.path.insert(0, REPO_ROOT)
        from tsf.variety_cta import check_camera_variety, check_clip_repeats
        errors.extend(check_camera_variety(beats))
        errors.extend(check_clip_repeats(beats))
        from tsf.skeletal_coverage import check_narration_coverage, check_skeletal_living_beings_map
        errors.extend(check_skeletal_living_beings_map(data))
        errors.extend(check_narration_coverage(data))
    return errors


def main() -> int:
    if len(sys.argv) < 2:
        print("Uso: python3 tools/validate-acting-map.py <acting-map.json>", file=sys.stderr)
        return 2
    p = Path(sys.argv[1])
    if not p.is_file():
        print(f"ERRO: arquivo não encontrado: {p}", file=sys.stderr)
        return 1
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"ERRO ao ler JSON {p}: {exc}", file=sys.stderr)
        return 1
    if data.get("schemaVersion") == "2.0" if isinstance(data, dict) else False:
        errs = validate_motion_map_v2(data, require_camera=not _is_delivered(str(p)))
    elif isinstance(data, dict) and data.get("schemaVersion") == "1.0" and not _is_delivered(str(p)):
        errs = ["schemaVersion '1.0' é o mapa de atuação HUMANA aposentado (30/12/2026, 14:40 BRT): produção nova usa schemaVersion '2.0' com sujeitos não humanos (templates/contracts/BRIEF_acting_map.md)"]
    else:
        errs = validate_acting_map(data)
    if errs:
        print(f"FAIL acting-map ({len(errs)} erros):")
        for e in errs:
            print(f"  - {e}")
        return 1
    n_beats = len(data.get("beats", []))
    n_chars = len(data.get("characters", []))
    print(f"OK acting-map: {p} ({n_beats} beats, {n_chars} personagens, contexto isolado validado)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
