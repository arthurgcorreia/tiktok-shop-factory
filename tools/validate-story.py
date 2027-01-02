#!/usr/bin/env python3
"""Valida o contrato de historinha 3D original (contracts/story.json).

Uso:
  python3 tools/validate-story.py work/<slug>/contracts/story.json
"""
import json
from pathlib import Path
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REG_PATH = os.path.join(REPO, "library", "3d", "registry.json")

VALID_CATEGORIES = {
    "characters", "hair", "beards", "eyebrows", "clothes",
    "accessories", "props", "sets", "materials", "expressions", "animations",
}
REQUIRED_PHASES = {"hook", "product_solution", "cta"}
BANNED_RE = re.compile(
    r"character3d|character_v2\b|man-rigged|human-muscles-rigged|grab3d|"
    r"add_stylized_diorama_human|DioramaHuman",
    re.IGNORECASE,
)
# Desde 30/12/2026 (02:37 BRT, pedido do Arthur): malícia / flerte / duplo sentido leve são permitidos
# dentro do limite TikTok-safe (adultos vestidos, humor sugestivo). Proibido apenas conteúdo explícito/nudez.
EXPLICIT_UNSAFE_RE = re.compile(
    r"\b(nudez|pornografia|sexo expl[ií]cito|genit[aá]lia|menor de idade)\b",
    re.IGNORECASE,
)
PRODUCT_VIDEO_EXT_RE = re.compile(r"\.(mp4|mov|webm|mkv|avi|m4v)(\?|$)", re.IGNORECASE)
PRODUCT_VIDEO_WORD_RE = re.compile(
    r"\b(v[ií]deo do vendedor|v[ií]deo de terceiro|product video|clipe do produto|b-roll do produto)\b",
    re.IGNORECASE,
)
FIXED_OPENING_RE = re.compile(r"eu sei que voc[eê]", re.IGNORECASE)
LAUGH_TAG_RE = re.compile(r"\[(?:[^\]]*(?:laugh|chuckl|giggl|riso|risada|risinho|gargalhad|rindo)[^\]]*)\]", re.IGNORECASE)
# Desde 30/12/2026 (14:40 BRT, decisão do Arthur): vídeos 3D novos NÃO têm humanos atuando.
# Histórias são contadas por animais estilizados, objetos/mascotes expressivos ou cenas explicativas.
CAST_FORMATS = {
    # Desde 30/12/2026 (15:21 BRT, decisão do Arthur): bonequinhos simples de massinha são o elenco padrão.
    "clay_bonequinhos", "mixed_bonequinhos",
    "stylized_animals", "expressive_objects", "mascots", "explainer_3d", "mixed_nonhuman",
}
DEFAULT_CAST_FORMAT = "clay_bonequinhos"
SUBJECT_KINDS = {"clay_bonequinho", "animal", "object", "mascot", "explainer_element", "narrator_voice"}
RETIRED_HUMAN_RE = re.compile(
    r"rocketbox|char_studio_human|studio_human_rig|char_stylized_human|stylized_human|"
    r"rig[-_ ]?snow|rig[-_ ]?rain|snow\s*v?4|rain\s*v?3|nla_native_acting|rhubarb|"
    r"character_v2|man-rigged|human-muscles-rigged|grab3d|diorama_?human",
    re.IGNORECASE,
)
# O estilo simples de massinha (bonequinhos) voltou a ser permitido em 30/12/2026 15:21 BRT,
# somente pelo componente de biblioteca char_clay_bonequinho_v1.
BONEQUINHO_COMPONENT = "char_clay_bonequinho_v1"


def is_delivered_story(path):
    """story.json dentro de deliveries/ é histórico já entregue: regras novas de elenco não retroagem."""
    parts = os.path.abspath(path).replace("\\", "/").split("/")
    return "deliveries" in parts


LAUGH_WRITTEN_RE = re.compile(r"(?<!\w)(?:(?:ha){2,}h?|(?:he){2,}h?|(?:hi){2,}h?|k{3,}|(?:rs){2,})(?!\w)", re.IGNORECASE)


def _load_registry_ids():
    if not os.path.isfile(REG_PATH):
        return set()
    with open(REG_PATH, encoding="utf-8") as fh:
        data = json.load(fh)
    return {c.get("id") for c in (data.get("components") or []) if c.get("id")}


def validate_story_data(data, registry_ids=None, legacy_delivered=False):
    errors = []
    if registry_ids is None:
        registry_ids = _load_registry_ids()

    if not isinstance(data, dict):
        return ["story.json precisa ser um objeto JSON"]

    if data.get("version") != 1:
        errors.append(f"version precisa ser 1 (recebido: {data.get('version')!r})")
    if not str(data.get("slug") or "").strip():
        errors.append("slug ausente")
    if data.get("status") != "ready":
        errors.append(f"status precisa ser 'ready' antes de produzir (atual: {data.get('status')!r})")

    # 1. Produto e referência viral: mais de 10.000 curtidas verificadas (31/12/2026)
    prod = data.get("product") or {}
    ref_url = str(prod.get("referenceUrl") or "")
    if not re.match(r"^https://(www\.|vt\.|vm\.)?tiktok\.com/", ref_url):
        errors.append("product.referenceUrl precisa ser link válido do TikTok")
    likes = prod.get("referenceLikes")
    # Histórico já entregue não é reprocessado; se informar curtidas, elas continuam valendo.
    if not (legacy_delivered and "referenceLikes" not in prod):
        if not isinstance(likes, int) or isinstance(likes, bool) or likes <= 10000:
            errors.append(f"product.referenceLikes precisa ser > 10000 curtidas verificadas (atual: {likes!r})")
        if prod.get("referenceLikesVerified") is not True:
            errors.append("product.referenceLikesVerified precisa ser true (curtidas conferidas em fonte real)")
    if not legacy_delivered or prod.get("referenceCart") is not None:
        if prod.get("referenceCart") is not True:
            errors.append("product.referenceCart precisa ser true (carrinho laranja do TikTok Shop confirmado)")
    if not legacy_delivered or prod.get("referenceFormat") is not None:
        if prod.get("referenceFormat") not in ("3d", "2d"):
            errors.append("product.referenceFormat precisa ser 3d ou 2d; vídeos com pessoas reais filmadas são descartados")
    views = prod.get("referenceViews")
    if views is not None and (not isinstance(views, int) or isinstance(views, bool) or views < 0):
        errors.append(f"product.referenceViews é informativo e, se informado, precisa ser inteiro >= 0 (atual: {views!r})")
    if prod.get("modeledIn3D") is True:
        errors.append("PROIBIDO modelar o produto em 3D (product.modeledIn3D deve ser false)")
    sources = prod.get("realMediaSources") or []
    if not isinstance(sources, list) or len(sources) < 2:
        errors.append("product.realMediaSources precisa ter pelo menos 2 imagens oficiais originais do produto exato")
    else:
        for s_idx, src_item in enumerate(sources):
            s_txt = str(src_item or "").strip()
            if PRODUCT_VIDEO_EXT_RE.search(s_txt) or PRODUCT_VIDEO_WORD_RE.search(s_txt):
                errors.append(
                    f"product.realMediaSources[{s_idx}]: PROIBIDO vídeo de produto no 3D ({s_txt}); "
                    "use apenas imagens oficiais originais do produto exato"
                )
    if len(str(prod.get("painPoint") or "").strip()) < 10:
        errors.append("product.painPoint muito curto ou ausente")
    if len(str(prod.get("solutionRole") or "").strip()) < 10:
        errors.append("product.solutionRole muito curto ou ausente")

    # 2. Situação original identificável
    sit = data.get("situation") or {}
    if sit.get("originalStory") is False:
        errors.append("situation.originalStory não pode ser false no padrão de historinha original")
    for k in ("premise", "relatabilityHook", "universalAudience", "setting"):
        if len(str(sit.get(k) or "").strip()) < 5:
            errors.append(f"situation.{k} ausente ou muito curto")
    if FIXED_OPENING_RE.search(str(sit.get("relatabilityHook") or "")):
        errors.append("situation.relatabilityHook usa abertura fixa proibida ('Eu sei que você...')")

    # 3. Personagens com personalidade e sub-componentes animados
    chars = data.get("characters") or []
    if not isinstance(chars, list) or not chars:
        errors.append("characters precisa ter ao menos 1 personagem")
    for idx, ch in enumerate(chars):
        cname = ch.get("name") or f"characters[{idx}]"
        if len(str(ch.get("personality") or "").strip()) < 10:
            errors.append(f"personagem '{cname}': personality precisa descrever personalidade real (>= 10 chars)")
        comps = ch.get("components") or []
        if not comps:
            errors.append(f"personagem '{cname}': precisa mapear ao menos 1 componente em 'components'")
        for c in comps:
            cid = str(c.get("id") or "")
            if BANNED_RE.search(cid):
                errors.append(f"personagem '{cname}': componente banido ({cid})")
        subs = ch.get("subComponents") or []
        if len(subs) < 3:
            errors.append(
                f"personagem '{cname}': subComponents precisa mapear e animar ao menos 3 partes "
                "(ex.: olhos, boca, mãos/corpo)"
            )
        for sub in subs:
            if not str(sub.get("part") or "").strip() or len(str(sub.get("animation") or "").strip()) < 5:
                errors.append(f"personagem '{cname}': subComponent com 'part' ou 'animation' vazio/estático")

    # 4. Beats da história
    beats = data.get("beats") or []
    if not isinstance(beats, list) or len(beats) < 5:
        errors.append("beats precisa ter ao menos 5 beats de história")
    phases_seen = set()
    product_beat_ok = False
    for idx, b in enumerate(beats):
        bid = b.get("id") or f"beats[{idx}]"
        phase = b.get("phase")
        phases_seen.add(phase)
        if phase == "product_solution" and b.get("productRealMedia") is True:
            product_beat_ok = True
        if len(str(b.get("cameraMove") or "").strip()) < 5:
            errors.append(f"beat '{bid}': cameraMove ausente (câmera sempre viva)")
        if not (b.get("sfx") or []):
            errors.append(f"beat '{bid}': sfx vazio (toda animação/movimento precisa de efeito sonoro)")
        if not (b.get("animatedSubComponents") or []):
            errors.append(f"beat '{bid}': animatedSubComponents vazio (zero elementos estáticos)")
        b_txt = " ".join(str(b.get(k) or "") for k in ("dialogue", "voiceText", "summary", "action"))
        if LAUGH_TAG_RE.search(b_txt) or LAUGH_WRITTEN_RE.search(b_txt):
            errors.append(f"beat '{bid}': PROIBIDO risada ElevenLabs (tags [laughs]/riso escrito haha/kkk banidos)")
    missing_phases = REQUIRED_PHASES - phases_seen
    if missing_phases:
        errors.append(f"beats sem fase(s) obrigatória(s): {', '.join(sorted(missing_phases))}")
    if "product_solution" in phases_seen and not product_beat_ok:
        errors.append("beat de 'product_solution' precisa declarar productRealMedia: true")

    # 5. Meme easter eggs (pequenos, criativos, TikTok-safe)
    eggs = data.get("memeEasterEggs") or []
    if not isinstance(eggs, list) or not eggs:
        errors.append("memeEasterEggs precisa ter ao menos 1 detalhe/easter egg sutil (ex.: 67, farmando aura)")
    for idx, egg in enumerate(eggs):
        joined = " ".join(str(egg.get(k) or "") for k in ("meme", "placement", "subtletyNote"))
        if EXPLICIT_UNSAFE_RE.search(joined):
            errors.append(f"memeEasterEggs[{idx}]: conteúdo explícito/inseguro para o TikTok (proibido)")

    # 6. Mapa de componentes (reuso + criação parametrizada)
    cmap = data.get("componentMap") or {}
    reused = cmap.get("reused")
    created = cmap.get("created")
    if not isinstance(reused, list) or not isinstance(created, list):
        errors.append("componentMap precisa ter listas 'reused' e 'created'")
    else:
        if not reused and not created:
            errors.append("componentMap não pode ter 'reused' e 'created' ambos vazios")
        for item in reused:
            cid = str(item.get("id") or "")
            if BANNED_RE.search(cid):
                errors.append(f"componentMap.reused usa item banido: {cid}")
            elif registry_ids and cid not in registry_ids:
                errors.append(f"componentMap.reused referencia id inexistente em library/3d/registry.json: {cid}")
        for item in created:
            cid = str(item.get("id") or "")
            if BANNED_RE.search(cid):
                errors.append(f"componentMap.created usa nome banido: {cid}")
            if item.get("category") not in VALID_CATEGORIES:
                errors.append(f"componentMap.created '{cid}': categoria inválida ({item.get('category')!r})")
            vp = item.get("variantsPlanned") or []
            if not isinstance(vp, list) or len(vp) < 2:
                errors.append(f"componentMap.created '{cid}': precisa planejar >= 2 variantes reutilizáveis")

    # 6b. Elenco sem humanos atuando (desde 30/12/2026, 14:40 BRT) — não retroage em deliveries/
    if not legacy_delivered:
        cast = data.get("castFormat")
        bonequinho_cast = cast in ("clay_bonequinhos", "mixed_bonequinhos")
        if cast not in CAST_FORMATS:
            errors.append(
                f"castFormat obrigatório em produção 3D nova ({cast!r}); use um de {sorted(CAST_FORMATS)} "
                "(elenco padrão: bonequinhos simples de massinha, desde 30/12/2026 15:21 BRT)"
            )
        for idx, ch in enumerate(chars if isinstance(chars, list) else []):
            if not isinstance(ch, dict):
                continue
            cname = ch.get("name") or f"characters[{idx}]"
            kind = str(ch.get("subjectKind") or "")
            if kind not in SUBJECT_KINDS:
                errors.append(
                    f"personagem '{cname}': subjectKind obrigatório ({kind!r}); use um de {sorted(SUBJECT_KINDS)} "
                    "(humanos atuando aposentados)"
                )
            comp_ids = [str(c.get("id") or "") for c in (ch.get("components") or []) if isinstance(c, dict)]
            if kind == "clay_bonequinho" and BONEQUINHO_COMPONENT not in comp_ids:
                errors.append(
                    f"personagem '{cname}': bonequinho precisa usar o componente {BONEQUINHO_COMPONENT} "
                    "(estilo simples de massinha dos vídeos que deram certo)"
                )
            if kind != "clay_bonequinho" and bonequinho_cast and cast == "clay_bonequinhos":
                errors.append(f"personagem '{cname}': castFormat clay_bonequinhos exige subjectKind clay_bonequinho (ou use mixed_bonequinhos)")
            m = RETIRED_HUMAN_RE.search(json.dumps(ch, ensure_ascii=False))
            if m:
                errors.append(f"personagem '{cname}': humano atuando aposentado ({m.group(0)}); use animal, objeto, mascote ou cena explicativa")
        if isinstance(cmap, dict):
            for item in (cmap.get("reused") or []) + (cmap.get("created") or []):
                if isinstance(item, dict):
                    m = RETIRED_HUMAN_RE.search(str(item.get("id") or ""))
                    if m:
                        errors.append(f"componentMap usa humano atuando aposentado: {item.get('id')}")

        if REPO not in sys.path:
            sys.path.insert(0, REPO)
        from tsf.character_standard import check_story
        errors.extend(check_story(data, REPO))

    # 7. Texturas e iluminação (sem plástico liso)
    tl = data.get("texturesAndLighting") or {}
    if tl.get("noFlatPlastic") is not True:
        errors.append("texturesAndLighting.noFlatPlastic precisa ser true")
    if not (tl.get("setTextures") or []) or not (tl.get("characterTextures") or []):
        errors.append("texturesAndLighting precisa listar setTextures e characterTextures")

    if not legacy_delivered:
        if REPO not in sys.path:
            sys.path.insert(0, REPO)
        from tsf.variety_cta import check_cta
        errors.extend(check_cta(data.get("cta"), "story.json"))
    return errors


def check_file(path):
    if not os.path.isfile(path):
        return [f"arquivo story.json não encontrado: {path}"]
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except ValueError as exc:
        return [f"story.json inválido: {exc}"]
    errors = validate_story_data(data, legacy_delivered=is_delivered_story(path))
    if not is_delivered_story(path):
        if REPO not in sys.path:
            sys.path.insert(0, REPO)
        from tsf.variety_cta import check_script_cta, sibling_script
        sp = sibling_script(path)
        if sp:
            try:
                script = json.loads(Path(sp).read_text(encoding="utf-8"))
            except Exception as exc:
                errors.append(f"script.json invalido: {exc}")
            else:
                errors.extend(check_script_cta(script, "script.json"))
    return errors


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    if not argv:
        print("uso: python3 tools/validate-story.py <caminho/para/story.json>", file=sys.stderr)
        return 2
    errors = check_file(argv[0])
    for err in errors:
        print("FALHA " + err)
    if errors:
        print(f"{len(errors)} falha(s) no contrato story.json")
        return 1
    print(f"ok: {argv[0]} válido")
    return 0


if __name__ == "__main__":
    sys.exit(main())
