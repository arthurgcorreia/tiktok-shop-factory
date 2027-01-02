"""Regras 2.0.7: variedade de camera/clipes e CTA gritada por personagem."""
from __future__ import annotations

import json
import os
from collections import Counter
from typing import Any

CTA_DELIVERY = "grito_desesperado"
NARRATOR_NAMES = {"narrador", "narrator", "voz", "locutor"}
SCARED_WORDS = ("assust", "desesper", "grito", "urgent", "panic", "pavor", "susto")


def check_camera_variety(beats: list) -> list[str]:
    errors: list[str] = []
    effects = []
    ids = []
    for i, beat in enumerate(beats):
        if not isinstance(beat, dict):
            continue
        cam = beat.get("camera")
        if not isinstance(cam, dict):
            continue
        effects.append(str(cam.get("effect") or "").strip().lower())
        ids.append(str(beat.get("id") or f"beat_{i}"))
    n = len(effects)
    for i in range(n):
        for dist in (1, 2):
            j = i + dist
            if j < n and effects[i] and effects[i] == effects[j]:
                kind = "consecutivos" if dist == 1 else "proximos"
                errors.append(
                    f"beats '{ids[i]}' e '{ids[j]}': mesmo efeito de camera '{effects[i]}' em beats {kind} "
                    "(distancia de ate 2 beats; varie os efeitos, AGENTS.md 2.0.7)"
                )
    if n >= 6 and effects:
        counts = Counter(e for e in effects if e)
        if counts:
            eff, cnt = counts.most_common(1)[0]
            if cnt > n * 0.30:
                errors.append(
                    f"efeito de camera '{eff}' domina o video ({cnt}/{n} beats, acima de 30%; AGENTS.md 2.0.7)"
                )
        if len(counts) < 5:
            errors.append(
                f"poucos efeitos de camera distintos ({len(counts)} < 5 em {n} beats; varie os efeitos, AGENTS.md 2.0.7)"
            )
    return errors


def check_clip_repeats(beats: list) -> list[str]:
    errors: list[str] = []
    last: dict[str, tuple[str, str]] = {}
    for i, beat in enumerate(beats):
        if not isinstance(beat, dict):
            continue
        bid = str(beat.get("id") or f"beat_{i}")
        motion = beat.get("motion")
        if not isinstance(motion, dict):
            continue
        for name, ent in motion.items():
            if not isinstance(ent, dict):
                continue
            acts = ent.get("actions")
            if not isinstance(acts, list) or not acts:
                continue
            clips = []
            for k, action in enumerate(acts):
                if not isinstance(action, dict):
                    continue
                clip = str(action.get("clip") or "").strip()
                if not clip:
                    errors.append(
                        f"beat '{bid}'/{name}/actions[{k}]: clip obrigatorio (id do clipe de movimento; AGENTS.md 2.0.7)"
                    )
                    continue
                clips.append(clip)
            if not clips:
                continue
            prev = last.get(name)
            if prev and prev[0] == clips[0]:
                errors.append(
                    f"beat '{bid}'/{name}: clip '{clips[0]}' repetido em acoes seguidas do mesmo personagem "
                    f"(anterior em '{prev[1]}'; a animacao nao pode recomecar, AGENTS.md 2.0.7)"
                )
            for a, b in zip(clips, clips[1:]):
                if a == b:
                    errors.append(
                        f"beat '{bid}'/{name}: clip '{a}' repetido em acoes seguidas do mesmo personagem (AGENTS.md 2.0.7)"
                    )
            last[name] = (clips[-1], bid)
    return errors


def check_cta(cta: Any, where: str) -> list[str]:
    errors: list[str] = []
    if not isinstance(cta, dict):
        return [f"{where}: cta obrigatorio com delivery '{CTA_DELIVERY}' (CTA gritada por personagem, AGENTS.md 2.0.7)"]
    if cta.get("delivery") != CTA_DELIVERY:
        errors.append(f"{where}: cta.delivery deve ser '{CTA_DELIVERY}' (recebido: {cta.get('delivery')!r})")
    speaker = str(cta.get("speaker") or "").strip()
    if len(speaker) < 2 or speaker.lower() in NARRATOR_NAMES:
        errors.append(f"{where}: cta.speaker deve ser um personagem, nao o narrador (recebido: {speaker!r})")
    kind = str(cta.get("speakerKind") or "").strip()
    if kind in ("narrator", "narrador"):
        errors.append(f"{where}: cta.speakerKind nao pode ser narrador")
    line = str(cta.get("line") or cta.get("text") or "").strip()
    if len(line) < 4:
        errors.append(f"{where}: cta.line obrigatoria")
    voice = cta.get("voice")
    if not isinstance(voice, dict):
        errors.append(f"{where}: cta.voice obrigatorio (intensidade de grito, emocao assustada/desesperada, volume mais alto)")
    else:
        intensity = str(voice.get("intensity") or "").strip().lower()
        if intensity not in ("grito", "shout", "grito_alto"):
            errors.append(f"{where}: cta.voice.intensity deve ser grito (recebido: {voice.get('intensity')!r})")
        emotion = str(voice.get("emotion") or "").strip().lower()
        if not any(w in emotion for w in SCARED_WORDS):
            errors.append(f"{where}: cta.voice.emotion deve ser assustado/desesperado (recebido: {voice.get('emotion')!r})")
        volume = str(voice.get("volume") or "").strip().lower()
        if volume not in ("mais_alto", "alto", "louder"):
            errors.append(f"{where}: cta.voice.volume deve ser mais_alto (recebido: {voice.get('volume')!r})")
        model = str(voice.get("model") or "").strip()
        if model and model != "eleven_v4":
            errors.append(f"{where}: cta.voice.model deve ser eleven_v4")
    acting = str(cta.get("acting") or "").strip().lower()
    if not any(w in acting for w in SCARED_WORDS):
        errors.append(f"{where}: cta.acting deve descrever atuacao assustada/desesperada do personagem")
    blob = json.dumps(cta, ensure_ascii=False).lower()
    if any(tok in blob for tok in ("[laugh", "risada", "kkk", "haha")):
        errors.append(f"{where}: risada proibida na CTA")
    return errors


def check_script_cta(script: dict, where: str = "script.json") -> list[str]:
    errors = check_cta(script.get("cta"), where)
    lines = ((script.get("narrationPlan") or {}).get("lines") or [])
    if isinstance(lines, list) and lines:
        last = lines[-1] if isinstance(lines[-1], dict) else {}
        delivery = last.get("delivery") or (script.get("cta") or {}).get("delivery")
        speaker = str(last.get("speaker") or "")
        if last.get("delivery") not in (None, CTA_DELIVERY) and delivery != CTA_DELIVERY:
            errors.append(f"{where}: ultima fala deve ter delivery '{CTA_DELIVERY}'")
        if speaker.strip().lower() in NARRATOR_NAMES:
            errors.append(f"{where}: ultima fala (CTA) nao pode ser do narrador calmo")
    return errors


def sibling_script(story_path: str) -> str | None:
    folder = os.path.dirname(os.path.abspath(story_path))
    cand = os.path.join(folder, "script.json")
    return cand if os.path.isfile(cand) else None
