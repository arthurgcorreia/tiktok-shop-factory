"""Roteiro de narração detalhado: falas por cena, elenco, emoção, entonação, pausas e ênfase."""
from tsf.blueprint import RULE_FROM
from tsf import voices as V

LINE_FIELDS = ("sceneId", "speaker", "voiceId", "text", "emotion", "intonation", "pauses", "emphasis")


def _voice_ids(segments):
    ids = []
    for seg in segments or []:
        vid = str((seg or {}).get("voiceId") or "").strip()
        if vid and vid not in ids:
            ids.append(vid)
    return ids


def validate_narration(script):
    """Reprova roteiro novo sem plano de vozes completo. Roteiro antigo passa."""
    errs = []
    from tsf.edit_format import edit_format_of
    from tsf import aura_rules
    if edit_format_of(script) == "drop-aura" and (script or {}).get("slug") not in aura_rules.LEGACY_AURA_SLUGS:
        if (script or {}).get("voiceText") or (script or {}).get("voiceSegments"):
            errs.append("Aura Drop é somente música: remova voiceText e voiceSegments")
        return errs
    created = str((script or {}).get("createdAt") or "")
    if created < RULE_FROM:
        return errs
    plan = script.get("narrationPlan")
    segs = script.get("voiceSegments")
    if not isinstance(plan, dict):
        errs.append("narrationPlan obrigatório antes de gerar áudio")
        plan = {}
    try:
        count = int(plan.get("voiceCount"))
    except (TypeError, ValueError):
        count = 0
    if count not in (1, 2, 3):
        errs.append("narrationPlan.voiceCount deve ser 1, 2 ou 3, conforme a referência")
    cast = plan.get("cast")
    if not isinstance(cast, list) or not cast:
        errs.append("narrationPlan.cast lista cada voz (speaker, voiceId, voiceName, why)")
        cast = []
    elif count and len(cast) != count:
        errs.append("narrationPlan.cast tem %d vozes, voiceCount é %s" % (len(cast), count))
    seen = set()
    for i, voice in enumerate(cast, 1):
        if not isinstance(voice, dict):
            errs.append("narrationPlan.cast[%d] inválido" % i)
            continue
        for field in ("speaker", "voiceId", "voiceName", "why"):
            if len(str(voice.get(field) or "").strip()) < 2:
                errs.append("narrationPlan.cast[%d].%s vazio" % (i, field))
        vid = str(voice.get("voiceId") or "").strip()
        rejected, reason = V.is_rejected_voice(vid, voice.get("voiceName"))
        if rejected:
            errs.append("narrationPlan.cast[%d]: %s" % (i, reason))
        if vid:
            seen.add(vid)
    if count and seen and len(seen) != count:
        errs.append("narrationPlan.cast precisa de %d voice_id distintos" % count)
    lines = plan.get("lines")
    if not isinstance(lines, list) or len(lines) < 4:
        errs.append("narrationPlan.lines divide as falas por cena (mínimo 4 linhas)")
        lines = []
    shot_ids = {str(s.get("id")) for s in (script.get("shots") or []) if isinstance(s, dict)}
    for i, line in enumerate(lines, 1):
        if not isinstance(line, dict):
            errs.append("narrationPlan.lines[%d] inválida" % i)
            continue
        for field in LINE_FIELDS:
            if len(str(line.get(field) or "").strip()) < 1:
                errs.append("narrationPlan.lines[%d].%s vazio" % (i, field))
        sid = str(line.get("sceneId") or "")
        if shot_ids and sid and sid not in shot_ids:
            errs.append("narrationPlan.lines[%d].sceneId %s não existe nos shots" % (i, sid))
        rejected, reason = V.is_rejected_voice(line.get("voiceId"), line.get("voiceName"))
        if rejected:
            errs.append("narrationPlan.lines[%d]: %s" % (i, reason))
    if not isinstance(segs, list) or not segs:
        errs.append("voiceSegments obrigatório em roteiro novo: cada fala com voz, emoção e pausa")
        return errs
    ids = _voice_ids(segs)
    if count and ids and len(ids) != count:
        errs.append("voiceSegments usa %d vozes, narrationPlan.voiceCount é %s" % (len(ids), count))
    if len(ids) > 3:
        errs.append("no máximo 3 vozes distintas")
    for i, seg in enumerate(segs, 1):
        if not isinstance(seg, dict):
            continue
        for field in ("emotion", "intonation", "emphasis"):
            if len(str(seg.get(field) or "").strip()) < 2:
                errs.append("voiceSegments[%d].%s obrigatório (emoção, entonação e ênfase)" % (i, field))
        if not str(seg.get("voiceId") or "").strip():
            errs.append("voiceSegments[%d].voiceId obrigatório" % i)
        if seg.get("pauseAfterMs") is None and i < len(segs):
            errs.append("voiceSegments[%d].pauseAfterMs obrigatório entre falas" % i)
    copy = str(plan.get("copyNotes") or "").strip()
    if len(copy) < 16:
        errs.append("narrationPlan.copyNotes explica a copy em pt-BR natural")
    return errs
