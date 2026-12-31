"""Contratos entre o CLI e o agente (as partes que pedem julgamento criativo).

O CLI escreve o modelo em work/<slug>/contracts/<nome>.json com "status": "draft" e marcadores <PREENCHER ...>.
O agente preenche, troca "status" para "ready" e roda o estágio de novo. O CLI valida; se faltar algo, explica e para (exit 3).
Ver docs/CONTRATOS.md para o formato completo de cada um."""
import re, unicodedata

from tsf.audio_link import validate_optional_audio
from tsf.edit_format import edit_format_of, is_drop_format
from tsf.reference import extract_tiktok_reference, is_tiktok_video_url
from tsf.util import has_placeholder

FORBIDDEN_TAGS = {"#fyp", "#foryou", "#foryoupage", "#viral", "#fy", "#parati", "#pravoce"}
CHECK_KEYS = ["format3dExplainer", "hookHowItWorks2s", "crossSectionMechanism", "satisfyingResult", "mythBusting", "wrongWayCompared",
              "realProductCutoutLate", "socialProof", "commentQuestion", "visualChangeEvery3s", "noAiImageVideo", "sfxLayerStandard",
              "cartCtaFormat", "maxFiveHashtags", "coverDeliverable", "relatableCharacter", "followsReferenceConstruction"]
# regra nova só vale para roteiros criados a partir desta data (createdAt no script.json; sem data = vale)
CHECK_REQUIRED_FROM = {"relatableCharacter": "2026-12-15", "followsReferenceConstruction": "2026-12-27"}
CHECK_LEGACY_STRUCTURE = {"format3dExplainer", "crossSectionMechanism", "satisfyingResult", "mythBusting", "wrongWayCompared", "relatableCharacter"}
HASHTAG_RULE_FROM = "2026-12-15"
# Pedido do Arthur em 18/12/2026 (14:50 BRT): o gancho segue o padrão do que já deu certo, sem frase fixa.
# O vídeo que viralizou (corda-pular-3d-v1) abre com "Como funciona uma corda de pular com rolamento?",
# então nenhuma abertura é proibida nem obrigatória pelo validador, para roteiros de qualquer data.
# A regra de 16/12/2026 (painPoint + fala em 2ª pessoa) foi revogada em 18/12/2026 e não é mais validada.
HASHTAG_MIN_POSTS = 15_000
HASHTAG_TARGET_POSTS = 50_000
SHOT_KINDS = ["hook", "character", "problem", "mechanism", "satisfying", "myth", "wrong", "tip", "product", "proof", "howto", "cta", "other"]
PILL_STYLES = ["white", "blue", "red", "yellow", "green", "orange"]


def research_template(meta):
    a = (meta or {}).get("shop_anchor") or {}
    return {
        "status": "draft",
        "_instrucoes": "Preencha com dados REAIS do TikTok Shop BR (TokConnect, FastMoss, Kalodata, página do produto). Nunca invente número de vendas: sem fonte, soldCount = null. referenceUrl é o link do vídeo do TikTok com o produto na cesta amarela (obrigatório para o Arthur postar). Troque status para 'ready'.",
        "productName": a.get("title") or "<PREENCHER nome EXATO do produto no TikTok Shop BR>",
        "productId": a.get("product_id"),
        "tiktokShopUrl": a.get("url") or "<PREENCHER url do produto no TikTok Shop>",
        "referenceUrl": extract_tiktok_reference(meta) or "<PREENCHER link do vídeo de referência no TikTok>",
        "audioUrl": None,
        "audioLabel": None,
        "searchTerm": None,
        "searchTermEvidence": None,
        "soldCount": None,
        "soldCountExample": {"value": 5781, "text": "+5 mil vendidos", "window": "30 dias", "sourceUrl": "https://tokconnect.com/...", "checkedAt": "2026-12-14"},
        "soldCountNote": "<PREENCHER: fonte do número, ou por que não há número real>",
        "priceRange": "<PREENCHER faixa de preço com fontes>",
        "whyProduct": "<PREENCHER por que esse produto (tendência, quantos criadores postam, crescimento)>",
        "trend": {"creatorsPosting": None, "referenceViews": (meta or {}).get("views"), "referenceLikes": (meta or {}).get("likes"), "referenceLikesVerified": isinstance((meta or {}).get("likes"), int) and not isinstance((meta or {}).get("likes"), bool), "sources": []},
        "photos": [{"file": "assets/product/raw/<arquivo>", "sourceUrl": "<PREENCHER>"}],
        "cutouts": ["assets/cutout/<produto>_cut.png"],
        "variationOf": None,
    }


def validate_research(r):
    errs = []
    if r.get("status") != "ready": errs.append("status != 'ready'")
    if has_placeholder({k: v for k, v in r.items() if not k.startswith("_") and k != "soldCountExample"}): errs.append("ainda há <PREENCHER> no contrato")
    if not (r.get("productName") or "").strip(): errs.append("productName vazio")
    ref = extract_tiktok_reference(r.get("referenceUrl"), r.get("reference"))
    if not ref or not is_tiktok_video_url(ref):
        errs.append("referenceUrl precisa ser o link real do vídeo de referência no TikTok (cesta amarela)")
    errs.extend(validate_optional_audio(r.get("audioUrl"), r.get("audioLabel"), where="research.json"))
    evidence = r.get("searchTermEvidence") or {}
    notes = ""
    if isinstance(evidence, dict):
        notes = str(evidence.get("notes") or "")
    blob = " ".join([str(r.get("searchTerm") or ""), notes, str(r.get("_instrucoes") or "")]).lower()
    if "creator search insights" in blob:
        errs.append("não use Creator Search Insights; searchTerm não é exigido")
    sc = r.get("soldCount")
    if sc is not None:
        if not isinstance(sc, dict) or not str(sc.get("sourceUrl", "")).startswith("http"): errs.append("soldCount precisa de sourceUrl real (ou null)")
        if not re.search(r"vendid", str(sc.get("text", "")), re.I): errs.append("soldCount.text deve ser '+X mil vendidos'")
    return errs


def script_template(research, analysis):
    name = (research or {}).get("productName", "<produto>")
    sold = ((research or {}).get("soldCount") or {}).get("text")
    return {
        "status": "draft",
        "createdAt": __import__("datetime").date.today().isoformat(),
        "_instrucoes": "Siga AGENTS.md. Replique a construção da referência (contracts/reference-blueprint.json): gancho, estilo, personagens, cenários, paleta, câmera, cortes, legendas, narrativa, vozes e som. "
                       "Padronize só o processo técnico e a qualidade. Roteiro 140–170 palavras (45–60 s, eleven_v4). "
                       "Gancho no padrão do que já deu certo e da referência, sem frase fixa. Consulte analytics/GANCHOS.md. "
                       "Antes do áudio, preencha narrationPlan e voiceSegments: 1, 2 ou 3 vozes, quem fala cada linha, voice_id, emoção, entonação, pausas e ênfases. "
                       "Will (CstacWqMhJQlnfLPxRG4) só quando a referência não pedir outro narrador. "
                       "Shots: siga os cortes da referência (startWord = palavra/trecho da fala onde o shot começa). Produto real em foto original. "
                       "Pílulas: 1–3 palavras, 'at' = palavra da fala onde aparece. Troque status para 'ready'.",
        "productName": name,
        "editFormat": "reference",
        "audioUrl": (research or {}).get("audioUrl"),
        "audioLabel": (research or {}).get("audioLabel"),
        "caption": "<PREENCHER texto curto (≤100 caracteres) + até 5 hashtags: exatamente 1 #tiktokshopbrasil + tags do nicho ≥ 50 mil posts (nunca < 15 mil)>",
        "hashtagCounts": {"#tiktokshopbrasil": "<PREENCHER stats.videoCount do TikTok>"},
        "cartCta": "<PREENCHER NOME EM CAIXA ALTA AQUI (≤30)>",
        "spokenCta": "<PREENCHER ... toca em <produto> aqui embaixo>",
        "commentQuestion": "<PREENCHER pergunta que puxa comentário?>",
        "socialProofText": sold,
        "socialProofUnavailable": sold is None,
        "voiceText": "<PREENCHER [curious] abertura no padrão do que já deu certo e da referência. ... (audio tags do V4, números por extenso)>",
        "voiceSegments": None,
        "narrationPlan": {
            "voiceCount": "<PREENCHER 1, 2 ou 3 conforme a referência>",
            "cast": [{"speaker": "<PREENCHER>", "role": "narrator", "voiceId": "CstacWqMhJQlnfLPxRG4",
                      "voiceName": "Will", "why": "<PREENCHER por que esta voz casa com a referência>"}],
            "lines": [{"sceneId": "s01", "speaker": "<PREENCHER>", "voiceId": "<PREENCHER>",
                       "text": "<PREENCHER fala desta cena>", "emotion": "<PREENCHER>",
                       "intonation": "<PREENCHER>", "pauses": "<PREENCHER>", "emphasis": "<PREENCHER>"}],
            "copyNotes": "<PREENCHER copy natural em pt-BR, falas bem divididas>",
        },
        "referenceReplication": {
            "hook": "<PREENCHER>", "visualStyle": "<PREENCHER>", "characters": "<PREENCHER>",
            "sets": "<PREENCHER>", "palette": "<PREENCHER>", "framing": "<PREENCHER>",
            "camera": "<PREENCHER>", "cuts": "<PREENCHER>", "transitions": "<PREENCHER>",
            "captions": "<PREENCHER>", "narrative": "<PREENCHER>", "voices": "<PREENCHER>",
            "sound": "<PREENCHER>",
        },
        "title": ["<PREENCHER linha 1 da cena>", "<PREENCHER linha 2>"],
        "shots": [
            {"id": "s01", "kind": "hook", "startWord": None, "desc": "<PREENCHER abertura no padrão do que já deu certo + título da cena>"},
            {"id": "s02", "kind": "problem", "startWord": "<PREENCHER>", "desc": "<PREENCHER>"},
        ],
        "productShotId": "<PREENCHER id do primeiro shot com a FOTO ou VÍDEO REAL do produto (explicador ~75%; drop/surpresa no pico)>",
        "pills": [{"text": "<PREENCHER>", "style": "blue", "emoji": None, "slot": "S1", "at": "<palavra>", "dur": None}],
        "icons": [],
        "arrowAt": "toca",
        "captionFixes": {},
        "captionSkip": [],
        "cover": {"atShot": "<PREENCHER shot da composição da capa>", "titleLines": ["<PREENCHER linha 1 da cena>", "<PREENCHER linha 2>"],
                  "pill": {"text": sold or "<PREENCHER ou null>", "style": "yellow", "emoji": "🔥"},
                  "notes": "<PREENCHER composição da capa: assunto, título na área segura, rosto livre, alto contraste>"},
        "retentionFixes": [],
        "checks": {k: {"ok": False, "note": "<PREENCHER onde/como isso acontece no vídeo>"} for k in CHECK_KEYS},
        "referenceNotes": {"hookCopied": "<PREENCHER o que foi copiado da referência>", "analysisSummary": analysis or {}},
    }


def _norm(s):
    s = unicodedata.normalize("NFD", s.lower()); s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9 ]", " ", s)


def speech_text(voice_text):
    return re.sub(r"\s+", " ", re.sub(r"\[[^\]]*\]", " ", voice_text or "")).strip()


def _joined_title(lines):
    if isinstance(lines, str):
        return lines
    if isinstance(lines, list):
        return " ".join(str(x) for x in lines)
    return ""




def _extract_hashtag_count(raw_map, tag):
    if not isinstance(raw_map, dict):
        return None
    norm_map = {str(k).strip().lstrip("#").lower(): v for k, v in raw_map.items()}
    val = norm_map.get(str(tag).strip().lstrip("#").lower())
    if isinstance(val, int) and not isinstance(val, bool) and val >= 0:
        return val
    if isinstance(val, dict):
        for k in ("videoCount", "posts", "count"):
            sub = val.get(k)
            if isinstance(sub, int) and not isinstance(sub, bool) and sub >= 0:
                return sub
    return None


def validate_script(s, research=None):
    errs, warns = [], []
    if s.get("status") != "ready": errs.append("status != 'ready'")
    body = {k: v for k, v in s.items() if not k.startswith("_") and k != "referenceNotes"}
    if has_placeholder(body): errs.append("ainda há <PREENCHER> no contrato")
    cta = s.get("cartCta") or ""
    if not re.fullmatch(r"[A-ZÀ-Ý0-9 ]+ AQUI", cta): errs.append("cartCta deve ser NOME EM CAIXA ALTA + ' AQUI'")
    if len(cta) > 30: errs.append("cartCta > 30 caracteres")
    if re.search(r"LARANJA|CARRINHO|VERMELHO|BOT[AÃ]O|AMARELO|VERDE|ROSA", cta): errs.append("cartCta não pode citar cor/carrinho/botão")
    sp = s.get("spokenCta") or ""
    from tsf import aura_rules
    aura_music = edit_format_of(s) == "drop-aura" and s.get("slug") not in aura_rules.LEGACY_AURA_SLUGS
    if aura_music:
        if sp.strip(): errs.append("Aura Drop é somente música: remova spokenCta")
        center = s.get("centeredText") or ((s.get("auraOverlay") or {}).get("centeredText") if isinstance(s.get("auraOverlay"), dict) else None)
        errs.extend(aura_rules.text_errors(center))
        for finding in aura_rules.scan_audio_metadata(s, "script"):
            errs.append("Aura Drop é somente música: efeito sonoro ou voz proibido (%s)" % finding)
    else:
        if re.search(r"laranja|carrinho", sp, re.I): errs.append("spokenCta sem 'carrinho laranja'/cor")
        if "aqui embaixo" not in sp.lower() or "toca em" not in sp.lower(): errs.append("spokenCta deve dizer 'toca em <produto> aqui embaixo'")
        if cta and cta.replace(" AQUI", "").lower() not in _norm(sp).replace("  ", " ") and cta.replace(" AQUI", "").lower() not in sp.lower():
            errs.append("spokenCta deve usar o nome do cartCta (%s)" % cta.replace(" AQUI", "").lower())
    cap = s.get("caption") or ""
    tags = re.findall(r"#[\w\u00C0-\u017F]+", cap)
    tags_low = [t.lower() for t in tags]
    strict_tags = str(s.get("createdAt") or "9999") >= HASHTAG_RULE_FROM
    if not 1 <= len(tags) <= 5: errs.append("caption com 1–5 hashtags (tem %d)" % len(tags))
    if len(set(tags_low)) != len(tags_low): errs.append("hashtags repetidas na caption")
    if any(t in FORBIDDEN_TAGS for t in tags_low): errs.append("hashtag proibida (#fyp/#viral/#foryou...)")
    if strict_tags:
        shop_tags = [t for t in tags_low if "tiktokshop" in t]
        if tags_low.count("#tiktokshopbrasil") != 1 or len(shop_tags) != 1:
            errs.append("exige exatamente 1 hashtag #tiktokshopbrasil (sem outra tag de tiktokshop)")
    elif not any("tiktokshop" in t for t in tags_low):
        errs.append("falta 1 hashtag de TikTok Shop")
    hc = s.get("hashtagCounts")
    if strict_tags or hc is not None:
        if not isinstance(hc, dict):
            errs.append("hashtagCounts deve ser um mapa {'#tag': <stats.videoCount>}")
        else:
            seen_tags = set()
            for t in tags:
                tl = t.lower()
                if tl in seen_tags:
                    continue
                seen_tags.add(tl)
                cnt = _extract_hashtag_count(hc, t)
                if cnt is None:
                    errs.append("hashtagCounts sem contagem inteira válida para %s" % t)
                elif cnt < HASHTAG_MIN_POSTS:
                    errs.append("hashtag %s tem %d posts (mínimo: 15.000; alvo: ≥ 50.000)" % (t, cnt))
                elif cnt < HASHTAG_TARGET_POSTS:
                    warns.append("hashtag %s tem %d posts (alvo: ≥ 50.000)" % (t, cnt))
    if len(re.sub(r"#[\w\u00C0-\u017F]+", "", cap).strip()) > 110: errs.append("texto da legenda > ~100 caracteres")
    if not (s.get("commentQuestion") or "").strip().endswith("?"): errs.append("commentQuestion termina com '?'")
    vt = speech_text(s.get("voiceText"))
    # 18/12/2026: a abertura é livre para roteiros de qualquer data (o vídeo que viralizou abre com "Como funciona ...?").
    # 20/12/2026: entrega nova não pode voltar a abertura fixa "Eu sei que você...".
    if str(s.get("createdAt") or "") >= "2026-12-20":
        opening = (vt[:80] + " " + str(s.get("caption") or "")).lower()
        if "eu sei que você" in opening or "eu sei que voce" in opening:
            errs.append("gancho fixo proibido: não abra com 'Eu sei que você...'")
        cover_notes = str(((s.get("cover") or {}).get("notes") or "")).strip()
        if len(cover_notes) < 24 or cover_notes.startswith("<PREENCHER"):
            errs.append("cover.notes descreve a capa dedicada (docs/CAPA_PADRAO.md)")
    n = len(vt.split())
    fmt = edit_format_of(s)
    from tsf.edit_format import faithful_timing
    if s.get("followReferenceTiming") is not None and not faithful_timing(s):
        errs.append("followReferenceTiming inválido")
    if s.get("editFormat") not in (None, "") and fmt not in ("reference", "drop-aura", "surprise-reveal"):
        errs.append("editFormat inválido (use reference, drop-aura ou surprise-reveal)")
    if aura_music:
        if n: errs.append("Aura Drop é somente música: voiceText deve ficar vazio")
    elif is_drop_format(fmt):
        if not 40 <= n <= 175:
            errs.append("voiceText com %d palavras (formato %s: 40–175; a música carrega o drop)" % (n, fmt))
    elif faithful_timing(s):
        target_words = faithful_timing(s)[0] * 2.8
        if not max(60, int(target_words * 0.65)) <= n <= min(290, int(target_words * 1.3)):
            errs.append("voiceText com %d palavras fora da faixa para a duração da referência" % n)
    elif not 120 <= n <= 175:
        errs.append("voiceText com %d palavras (alvo 140–170 para 45–60 s)" % n)
    errs.extend(validate_optional_audio(s.get("audioUrl"), s.get("audioLabel"), where="script.json"))
    if re.search(r"\d", vt): warns.append("voiceText tem dígitos: no V4 prefira números por extenso (ex.: 'mil quatrocentos e cinquenta')")
    if not aura_music and "toca em" not in vt.lower(): errs.append("voiceText precisa conter o CTA falado ('toca em ... aqui embaixo')")
    if not aura_music and not re.search(r"\[[a-z ]+\]", s.get("voiceText") or ""): warns.append("voiceText sem audio tags do V4 ([curious], [excited], [short pause]...)")
    shots = s.get("shots") or []
    ids = [x.get("id") for x in shots]
    if len(shots) < 12: errs.append("poucos shots (%d): troca visual a cada 2–3 s pede ~18–24" % len(shots))
    if len(set(ids)) != len(ids): errs.append("ids de shot repetidos")
    if any(not re.fullmatch(r"s\d{2}", str(i)) for i in ids): errs.append("ids de shot no formato sNN (s01, s02...)")
    for x in ([] if aura_music else shots[1:]):
        if not x.get("startWord"): errs.append("shot %s sem startWord" % x.get("id"))
    kinds = {x.get("kind") for x in shots}
    created = str(s.get("createdAt") or "")
    if created >= "2026-12-27":
        for need in ("hook", "product", "cta"):
            if need not in kinds: errs.append("falta shot do tipo '%s'" % need)
    else:
        for need in ("hook", "mechanism", "satisfying", "myth", "wrong", "product", "cta"):
            if need not in kinds: errs.append("falta shot do tipo '%s' (estrutura do formato 3D)" % need)
    if s.get("productShotId") not in ids: errs.append("productShotId não é um shot")
    if s.get("socialProofText"):
        if not re.search(r"vendid", s["socialProofText"], re.I): errs.append("socialProofText deve ser '+X mil vendidos'")
        if research is not None and not research.get("soldCount"): errs.append("socialProofText sem soldCount com fonte no research.json (não inventar)")
    elif not s.get("socialProofUnavailable"): errs.append("sem socialProofText: marque socialProofUnavailable = true (sem número real)")
    for p in s.get("pills") or []:
        if p.get("style") not in PILL_STYLES: errs.append("pílula '%s' com estilo inválido" % p.get("text"))
        if len(str(p.get("text", "")).split()) > 4 and p.get("text") != cta: warns.append("pílula longa: '%s' (1–3 palavras)" % p.get("text"))
    ch = s.get("checks") or {}
    keys = [("followsReferenceConstruction" if (k == "format3dExplainer" and str(s.get("createdAt") or "") >= "2026-12-27")
             else ("format2dLego" if (k == "format3dExplainer" and s.get("format") == "2d") else k)) for k in CHECK_KEYS]
    if aura_music:
        keys = ["musicOnlyBeatSync" if k == "sfxLayerStandard" else k for k in keys]
    for k in keys:
        if k in CHECK_REQUIRED_FROM and str(s.get("createdAt") or "9999") < CHECK_REQUIRED_FROM[k]: continue
        if str(s.get("createdAt") or "") >= "2026-12-27" and k in CHECK_LEGACY_STRUCTURE: continue
        v = ch.get(k)
        if not (isinstance(v, dict) and v.get("ok") is True and str(v.get("note", "")).strip()):
            errs.append("checks.%s precisa de ok=true + nota" % k)
    vsegs = s.get("voiceSegments")
    allow_alt = str(s.get("createdAt") or "") >= "2026-12-27"
    if vsegs is not None:
        from tsf import voices as V
        if not isinstance(vsegs, list) or not vsegs:
            errs.append("voiceSegments deve ser uma lista não vazia (ou null para voz única)")
        else:
            has_narrator = False
            joined_parts = []
            for idx, seg in enumerate(vsegs, 1):
                try:
                    res = V.resolve_segment_voice(seg, allow_alt_narrator=allow_alt)
                except ValueError as exc:
                    errs.append("voiceSegments[%d]: %s" % (idx, exc))
                    continue
                if res["isNarrator"]:
                    has_narrator = True
                if seg.get("pauseAfterMs") is not None:
                    pm = seg.get("pauseAfterMs")
                    if isinstance(pm, bool) or not isinstance(pm, (int, float)) or not (0 <= pm <= 1500):
                        errs.append("voiceSegments[%d]: pauseAfterMs deve estar entre 0 e 1500 ms" % idx)
                joined_parts.append(res["text"])
            if not has_narrator:
                if allow_alt:
                    errs.append("voiceSegments precisa ter pelo menos 1 trecho de narrador")
                else:
                    errs.append("voiceSegments precisa ter pelo menos 1 trecho do narrador Will (%s)" % V.NARRATOR["voiceId"])
            if len(joined_parts) == len(vsegs):
                seg_words = _norm(speech_text(" ".join(joined_parts))).split()
                vt_words = _norm(vt).split()
                if seg_words != vt_words:
                    errs.append(
                        "texto falado de voiceSegments (%d palavras) diverge de voiceText (%d palavras)"
                        % (len(seg_words), len(vt_words))
                    )
    from tools.tiktok_insights.gate import script_errors
    errs.extend(script_errors(s))
    from tsf.narration import validate_narration
    from tsf.blueprint import replication_errors
    errs.extend(validate_narration(s))
    errs.extend(replication_errors(s))
    return errs, warns
