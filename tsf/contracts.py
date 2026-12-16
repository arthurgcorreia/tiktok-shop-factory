"""Contratos entre o CLI e o agente (as partes que pedem julgamento criativo).

O CLI escreve o modelo em work/<slug>/contracts/<nome>.json com "status": "draft" e marcadores <PREENCHER ...>.
O agente preenche, troca "status" para "ready" e roda o estágio de novo. O CLI valida; se faltar algo, explica e para (exit 3).
Ver docs/CONTRATOS.md para o formato completo de cada um."""
import re, unicodedata

from tsf.util import has_placeholder

FORBIDDEN_TAGS = {"#fyp", "#foryou", "#foryoupage", "#viral", "#fy", "#parati", "#pravoce"}
CHECK_KEYS = ["format3dExplainer", "hookHowItWorks2s", "crossSectionMechanism", "satisfyingResult", "mythBusting", "wrongWayCompared",
              "realProductCutoutLate", "socialProof", "commentQuestion", "visualChangeEvery3s", "noAiImageVideo", "sfxLayerStandard",
              "cartCtaFormat", "maxFiveHashtags", "coverDeliverable", "relatableCharacter"]
# regra nova só vale para roteiros criados a partir desta data (createdAt no script.json; sem data = vale)
CHECK_REQUIRED_FROM = {"relatableCharacter": "2026-12-15"}
HASHTAG_RULE_FROM = "2026-12-15"
# Gancho que entrega anúncio. Vale na fala (primeiras palavras), no título e na capa.
# Pedido do Arthur em 15/12/2026: parar de abrir com "você sabe como funciona um X?".
HOOK_RULE_FROM = "2026-12-15"
_AD_HOOK = re.compile(
    r"\b(?:como funcionam?|voce sabe|sabe como|voce sabia|sabia como|sabia que)\b"
)
# Pedido do Arthur em 16/12/2026: gancho na ferida emocional ("Eu sei que, quando você se olha no espelho, ...").
# Roteiros com createdAt >= esta data precisam de painPoint e de fala em 2ª pessoa nas primeiras palavras.
WOUND_HOOK_RULE_FROM = "2026-12-17"
_SECOND_PERSON = re.compile(r"\b(?:voce|voces|seu|sua|seus|suas|te|tu)\b")
HASHTAG_MIN_POSTS = 15_000
HASHTAG_TARGET_POSTS = 50_000
SHOT_KINDS = ["hook", "character", "problem", "mechanism", "satisfying", "myth", "wrong", "tip", "product", "proof", "howto", "cta", "other"]
PILL_STYLES = ["white", "blue", "red", "yellow", "green", "orange"]


def research_template(meta):
    a = (meta or {}).get("shop_anchor") or {}
    return {
        "status": "draft",
        "_instrucoes": "Preencha com dados REAIS do TikTok Shop BR (TokConnect, FastMoss, Kalodata, página do produto). Nunca invente número de vendas: sem fonte, soldCount = null. Troque status para 'ready'.",
        "productName": a.get("title") or "<PREENCHER nome EXATO do produto no TikTok Shop BR>",
        "productId": a.get("product_id"),
        "tiktokShopUrl": a.get("url") or "<PREENCHER url do produto no TikTok Shop>",
        "searchTerm": a.get("suggested_search") or a.get("keyword") or "<PREENCHER termo real que o comprador digita>",
        "searchTermEvidence": {"verified": False, "notes": "<PREENCHER de onde veio o termo>", "urls": []},
        "soldCount": None,
        "soldCountExample": {"value": 5781, "text": "+5 mil vendidos", "window": "30 dias", "sourceUrl": "https://tokconnect.com/...", "checkedAt": "2026-12-14"},
        "soldCountNote": "<PREENCHER: fonte do número, ou por que não há número real>",
        "priceRange": "<PREENCHER faixa de preço com fontes>",
        "whyProduct": "<PREENCHER por que esse produto (tendência, quantos criadores postam, crescimento)>",
        "trend": {"creatorsPosting": None, "referenceViews": (meta or {}).get("views"), "sources": []},
        "photos": [{"file": "assets/product/raw/<arquivo>", "sourceUrl": "<PREENCHER>"}],
        "cutouts": ["assets/cutout/<produto>_cut.png"],
        "variationOf": None,
    }


def validate_research(r):
    errs = []
    if r.get("status") != "ready": errs.append("status != 'ready'")
    if has_placeholder({k: v for k, v in r.items() if not k.startswith("_") and k != "soldCountExample"}): errs.append("ainda há <PREENCHER> no contrato")
    if not (r.get("productName") or "").strip(): errs.append("productName vazio")
    if not (r.get("searchTerm") or "").strip(): errs.append("searchTerm vazio")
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
        "_instrucoes": "Siga docs/FORMATO_3D_PADRAO.md e AGENTS.md. Roteiro 140–170 palavras (45–60 s com Will V4). "
                       "Gancho: entre no meio da cena e bata na ferida emocional/insegurança real do público, em 2ª pessoa, forte e até polêmico (modelo: 'Eu sei que, quando você se olha no espelho, ...'). Proibido abrir com 'Como funciona ...?', 'Você sabe como funciona...?' ou 'Você sabia...?'. "
                       "Shots: troca visual a cada 2–3 s (startWord = palavra/trecho da fala onde o shot começa). Produto real entra em ~75%. "
                       "Pílulas: 1–3 palavras, 'at' = palavra da fala onde aparece. Troque status para 'ready'.",
        "productName": name,
        "searchTerm": (research or {}).get("searchTerm"),
        "painPoint": "<PREENCHER a ferida emocional/insegurança real que o gancho toca (ex.: evita o espelho e as fotos por causa do peso)>",
        "caption": "<PREENCHER texto curto (≤100 caracteres) + até 5 hashtags: exatamente 1 #tiktokshopbrasil + tags do nicho ≥ 50 mil posts (nunca < 15 mil)>",
        "hashtagCounts": {"#tiktokshopbrasil": "<PREENCHER stats.videoCount do TikTok>"},
        "cartCta": "<PREENCHER NOME EM CAIXA ALTA AQUI (≤30)>",
        "spokenCta": "<PREENCHER ... toca em <produto> aqui embaixo>",
        "commentQuestion": "<PREENCHER pergunta que puxa comentário?>",
        "socialProofText": sold,
        "socialProofUnavailable": sold is None,
        "voiceText": "<PREENCHER [curious] frase de cena ou paradoxo, sem anunciar o formato. ... (audio tags do V4, números por extenso)>",
        "title": ["<PREENCHER linha 1 da cena>", "<PREENCHER linha 2>"],
        "shots": [
            {"id": "s01", "kind": "hook", "startWord": None, "desc": "<PREENCHER close 3D estranho + título da cena, sem 'como funciona'>"},
            {"id": "s02", "kind": "problem", "startWord": "<PREENCHER>", "desc": "<PREENCHER>"},
        ],
        "productShotId": "<PREENCHER id do primeiro shot com a FOTO REAL do produto (~75%)>",
        "pills": [{"text": "<PREENCHER>", "style": "blue", "emoji": None, "slot": "S1", "at": "<palavra>", "dur": None}],
        "icons": [],
        "arrowAt": "toca",
        "captionFixes": {},
        "captionSkip": [],
        "cover": {"atShot": "<PREENCHER shot mais bonito/satisfatório>", "titleLines": ["<PREENCHER linha 1 da cena>", "<PREENCHER linha 2>"],
                  "pill": {"text": sold or "<PREENCHER ou null>", "style": "yellow", "emoji": "🔥"}},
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


def _ad_hook(text, words=12):
    """True se as primeiras palavras são o gancho que entrega anúncio."""
    opening = " ".join(_norm(text or "").split()[:words])
    return bool(_AD_HOOK.search(opening))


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
    new_hook = str(s.get("createdAt") or "9999") >= HOOK_RULE_FROM
    if new_hook:
        if _ad_hook(vt):
            errs.append("gancho falado não pode abrir com 'como funciona', 'você sabe' ou 'você sabia' (soa anúncio). Entre no meio da cena.")
        if _AD_HOOK.search(_norm(_joined_title(s.get("title")))):
            errs.append("title do gancho não pode ser 'como funciona' / 'você sabe'. Use a frase curta da cena.")
        cover = s.get("cover") if isinstance(s.get("cover"), dict) else {}
        if _AD_HOOK.search(_norm(_joined_title(cover.get("titleLines")))):
            errs.append("cover.titleLines não pode ser 'como funciona' / 'você sabe'. Use a frase curta da cena.")
    elif not _norm(vt).strip().startswith("como funciona"):
        errs.append("voiceText deve começar com 'Como funciona ...?' (gancho em 2 s)")
    if str(s.get("createdAt") or "9999") >= WOUND_HOOK_RULE_FROM:
        pp = str(s.get("painPoint") or "").strip()
        if len(pp) < 10 or has_placeholder(pp):
            errs.append("painPoint obrigatório: descreva a ferida emocional/insegurança real que o gancho toca (AGENTS.md › Gancho de ferida emocional)")
        if not _SECOND_PERSON.search(" ".join(_norm(vt).split()[:8])):
            errs.append("gancho tem que falar com o espectador em 2ª pessoa nas primeiras palavras (ex.: 'Eu sei que, quando você se olha no espelho, ...')")
    n = len(vt.split())
    if not 120 <= n <= 175: errs.append("voiceText com %d palavras (alvo 140–170 para 45–60 s)" % n)
    if re.search(r"\d", vt): warns.append("voiceText tem dígitos: no V4 prefira números por extenso (ex.: 'mil quatrocentos e cinquenta')")
    if "toca em" not in vt.lower(): errs.append("voiceText precisa conter o CTA falado ('toca em ... aqui embaixo')")
    if not re.search(r"\[[a-z ]+\]", s.get("voiceText") or ""): warns.append("voiceText sem audio tags do V4 ([curious], [excited], [short pause]...)")
    shots = s.get("shots") or []
    ids = [x.get("id") for x in shots]
    if len(shots) < 12: errs.append("poucos shots (%d): troca visual a cada 2–3 s pede ~18–24" % len(shots))
    if len(set(ids)) != len(ids): errs.append("ids de shot repetidos")
    if any(not re.fullmatch(r"s\d{2}", str(i)) for i in ids): errs.append("ids de shot no formato sNN (s01, s02...)")
    for x in shots[1:]:
        if not x.get("startWord"): errs.append("shot %s sem startWord" % x.get("id"))
    kinds = {x.get("kind") for x in shots}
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
    keys = [("format2dLego" if (k == "format3dExplainer" and s.get("format") == "2d") else k) for k in CHECK_KEYS]  # 2D = modo opcional
    for k in keys:
        if k in CHECK_REQUIRED_FROM and str(s.get("createdAt") or "9999") < CHECK_REQUIRED_FROM[k]: continue
        v = ch.get(k)
        if not (isinstance(v, dict) and v.get("ok") is True and str(v.get("note", "")).strip()):
            errs.append("checks.%s precisa de ok=true + nota" % k)
    from tools.tiktok_insights.gate import script_errors
    errs.extend(script_errors(s))
    return errs, warns
