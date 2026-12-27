"""Análise cena a cena da referência e plano de replicação.

O CLI grava um rascunho em work/<slug>/contracts/reference-blueprint.json depois do analyze.
O agente descreve gancho, estilo, personagens, cenários, paleta, enquadramento, câmera,
cortes, transições, legendas, narrativa, vozes e som. Sem esse contrato pronto, research
e script não avançam em produção nova (createdAt >= 2026-12-28).
"""
from tsf.util import has_placeholder

RULE_FROM = "2026-12-27"
REQUIRED_FIELDS = (
    "formatObserved",
    "hook",
    "visualStyle",
    "characters",
    "sets",
    "palette",
    "framing",
    "camera",
    "cuts",
    "transitions",
    "captions",
    "narrative",
    "voices",
    "sound",
)
MIN_SCENE_FIELDS = ("id", "t0", "t1", "visual", "speech")


def _scene_drafts(cuts, duration, words):
    times = [0.0]
    for c in cuts or []:
        t = c.get("t") if isinstance(c, dict) else c
        try:
            t = float(t)
        except (TypeError, ValueError):
            continue
        if t > times[-1] + 0.15:
            times.append(t)
    if duration:
        try:
            duration = float(duration)
        except (TypeError, ValueError):
            duration = None
    if duration and (not times or duration > times[-1] + 0.15):
        times.append(duration)
    if len(times) < 2:
        times = [0.0, float(duration or 2.0)]
    scenes = []
    for i, (a, b) in enumerate(zip(times, times[1:]), 1):
        spoken = " ".join(
            w.get("text", "")
            for w in (words or [])
            if w.get("start") is not None and a <= float(w["start"]) < b
        ).strip()
        scenes.append({
            "id": "r%02d" % i,
            "t0": round(a, 3),
            "t1": round(b, 3),
            "visual": "<PREENCHER o que aparece nesta cena da referência>",
            "speech": spoken or "<PREENCHER fala desta cena, ou silêncio>",
            "camera": "<PREENCHER enquadramento e movimento de câmera>",
            "transitionOut": "<PREENCHER corte, transição ou continuidade>",
        })
    return scenes


def blueprint_template(analysis=None, cuts=None, words=None, original=False):
    analysis = analysis or {}
    duration = analysis.get("durationS")
    return {
        "status": "draft",
        "createdAt": __import__("datetime").date.today().isoformat(),
        "_instrucoes": (
            "Assista a referência cena a cena (analysis/contact_*.jpg, cuts.json, transcript.json). "
            "Descreva a construção do original. O nosso vídeo replica essa construção: gancho, estilo, "
            "personagens, cenários, paleta, enquadramentos, câmera, cortes, transições, legendas, "
            "narrativa, vozes e som. Não imponha o visual de outro vídeo nosso. "
            "Produto só em foto original real. Troque status para 'ready'."
        ),
        "original": bool(original or analysis.get("original")),
        "referenceUrl": analysis.get("link") or "<PREENCHER link do vídeo de referência no TikTok>",
        "formatObserved": "<PREENCHER 3d, 2d ou live>",
        "durationS": duration,
        "hook": "<PREENCHER gancho visual e falado dos 2 primeiros segundos>",
        "visualStyle": "<PREENCHER estilo visual da referência>",
        "characters": "<PREENCHER design e acting dos personagens>",
        "sets": "<PREENCHER cenários>",
        "palette": "<PREENCHER paleta>",
        "framing": "<PREENCHER enquadramentos>",
        "camera": "<PREENCHER câmera>",
        "cuts": "<PREENCHER ritmo de cortes>",
        "transitions": "<PREENCHER transições>",
        "captions": "<PREENCHER legendas da referência>",
        "narrative": "<PREENCHER estrutura narrativa>",
        "voices": {
            "count": "<PREENCHER 1, 2 ou 3>",
            "notes": "<PREENCHER quem fala, tom e troca de voz>",
        },
        "sound": "<PREENCHER música, SFX e silêncios da referência>",
        "productRevealPct": analysis.get("productFirstMentionPct"),
        "scenes": _scene_drafts(cuts, duration, words),
    }


def validate_blueprint(b, created_at=None):
    errs = []
    if not isinstance(b, dict):
        return ["reference-blueprint.json ausente ou inválido"]
    created = str(created_at or b.get("createdAt") or "")
    if created and created < RULE_FROM and b.get("status") != "ready":
        return []
    if b.get("status") != "ready":
        errs.append("status != 'ready'")
    body = {k: v for k, v in b.items() if not str(k).startswith("_")}
    if has_placeholder(body):
        errs.append("ainda há <PREENCHER> no blueprint da referência")
    for key in REQUIRED_FIELDS:
        val = b.get(key)
        if key == "voices":
            if not isinstance(val, dict):
                errs.append("voices precisa ser {count, notes}")
            else:
                try:
                    n = int(val.get("count"))
                except (TypeError, ValueError):
                    n = 0
                if n not in (1, 2, 3):
                    errs.append("voices.count deve ser 1, 2 ou 3")
                if len(str(val.get("notes") or "").strip()) < 12:
                    errs.append("voices.notes descreve o elenco da referência")
        elif key == "formatObserved":
            if str(val or "").strip().lower() not in ("3d", "2d", "live", "misto"):
                errs.append("formatObserved deve ser 3d, 2d, live ou misto")
        elif len(str(val or "").strip()) < 8:
            errs.append("%s descreve a referência cena a cena" % key)
    fmt = str(b.get("formatObserved") or "").strip().lower()
    if fmt and fmt not in ("3d", "2d", "live", "misto"):
        errs.append("formatObserved deve ser 3d, 2d, live ou misto")
    scenes = b.get("scenes")
    if not isinstance(scenes, list) or len(scenes) < 3:
        errs.append("scenes precisa de pelo menos 3 cenas da referência")
    else:
        for i, sc in enumerate(scenes, 1):
            if not isinstance(sc, dict):
                errs.append("scenes[%d] inválida" % i)
                continue
            for field in MIN_SCENE_FIELDS:
                if field in ("t0", "t1"):
                    try:
                        float(sc.get(field))
                    except (TypeError, ValueError):
                        errs.append("scenes[%d].%s precisa ser número" % (i, field))
                elif len(str(sc.get(field) or "").strip()) < 2:
                    errs.append("scenes[%d].%s vazio" % (i, field))
    if not b.get("original"):
        ref = str(b.get("referenceUrl") or "")
        if "tiktok.com" not in ref:
            errs.append("referenceUrl do blueprint precisa ser o vídeo do TikTok")
    return errs


def replication_errors(script, blueprint=None):
    """Roteiro novo precisa dizer o que copiou da referência, campo a campo."""
    errs = []
    created = str((script or {}).get("createdAt") or "")
    if created < RULE_FROM:
        return errs
    rep = (script or {}).get("referenceReplication")
    if not isinstance(rep, dict):
        return ["referenceReplication descreve o que foi copiado da referência"]
    needed = (
        "hook", "visualStyle", "characters", "sets", "palette", "framing",
        "camera", "cuts", "transitions", "captions", "narrative", "voices", "sound",
    )
    for key in needed:
        if len(str(rep.get(key) or "").strip()) < 8:
            errs.append("referenceReplication.%s diz como o vídeo replica a referência" % key)
    if blueprint and blueprint.get("formatObserved"):
        observed = str(blueprint.get("formatObserved")).lower()
        chosen = str((script or {}).get("format") or "").lower()
        if chosen in ("2d", "2d-hyperframes") and observed == "3d":
            errs.append("a referência é 3D: produza em 3D, salvo pedido explícito de 2D")
    return errs
