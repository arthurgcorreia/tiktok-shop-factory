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
