"""Padrão visual reafirmado pelo Arthur em 01/01/2027 ao descartar lencol-colchaz-casal-3d-v2."""
import json
import os
import re

from tsf.replacement import REPO, historical, read_json

BONE = "char_clay_bonequinho_v1"
CASTS = {"clay_bonequinhos", "mixed_bonequinhos", "stylized_animals",
         "expressive_objects", "mascots", "explainer_3d", "mixed_nonhuman"}
KINDS = {"clay_bonequinho", "animal", "object", "mascot", "explainer_element", "narrator_voice"}
RETIRED = re.compile(
    r"char_studio_human|studio_human_rig|fetch_studio_rigs|rig[-_](?:snow|rain)|"
    r"\b(?:snow|rain)\s*v?[34](?:\.\d+)?\b|"
    r"char_stylized_human|stylized_human|hair_stylized_v1|"
    r"rocketbox|anim_nla_native_acting|rhubarb|character3d|character_v2|"
    r"man-rigged|human-muscles-rigged|grab3d|diorama_?human",
    re.IGNORECASE,
)
REALISTIC = re.compile(
    r"subsurface|subsuperf|\bpbr\b|cinematic_craft|micro[-_ ]?relevo|"
    r"pele\s+(?:realista|humana)|realistic|satin_pajama|cotton_henley",
    re.IGNORECASE,
)
NEGATED = re.compile(r"\b(?:sem|não|nao|nunca|proibid[oa]s?|evitar|evite|no|without)\b", re.IGNORECASE)
MESSAGE = ("padrão rejeitado pelo Arthur (lencol-colchaz-casal-3d-v2); "
           "use os bonequinhos simples de massinha char_clay_bonequinho_v1")


def _ids(items):
    out = []
    if isinstance(items, list):
        for item in items:
            if isinstance(item, dict):
                if item.get("id"):
                    out.append(str(item["id"]))
            elif isinstance(item, str):
                out.append(item)
    return out


def registry(repo=REPO):
    data = read_json(os.path.join(repo, "library", "3d", "registry.json"))
    return {c.get("id"): c for c in data.get("components", []) if isinstance(c, dict)}


def check_story(data, repo=REPO, reg=None):
    errors = []
    if not isinstance(data, dict):
        return ["story.json precisa ser um objeto JSON"]
    reg = registry(repo) if reg is None else reg
    cmap = data.get("componentMap") or {}
    if not isinstance(cmap, dict):
        cmap = {}
    mapped = _ids(cmap.get("reused")) + _ids(cmap.get("created"))
    created = {c.get("id"): c for c in (cmap.get("created") or []) if isinstance(c, dict)}

    def component(cid, where):
        info = reg.get(cid) or created.get(cid) or {}
        signature = " ".join([cid, str(info.get("module") or ""), str(info.get("entrypoint") or "")])
        m = RETIRED.search(signature)
        if m:
            errors.append(f"{where}: componente aposentado {cid}; {MESSAGE}")
        elif info.get("category") == "characters":
            if info.get("status") == "deprecated":
                errors.append(f"{where}: personagem aposentado {cid}; {MESSAGE}")

    cast = data.get("castFormat")
    if cast not in CASTS:
        errors.append(f"castFormat atual ausente ou inválido ({cast!r}); {MESSAGE}")

    chars = data.get("characters") or []
    has_bone = False
    for i, ch in enumerate(chars if isinstance(chars, list) else []):
        if not isinstance(ch, dict):
            continue
        name = ch.get("name") or ch.get("id") or f"characters[{i}]"
        kind = ch.get("subjectKind")
        ids = _ids(ch.get("components"))
        if kind not in KINDS:
            errors.append(f"personagem '{name}': subjectKind inválido ({kind!r}); {MESSAGE}")
        if kind == "clay_bonequinho":
            has_bone = True
            if BONE not in ids:
                errors.append(f"personagem '{name}': falta {BONE}; {MESSAGE}")
        for cid in ids:
            component(cid, f"personagem '{name}'")
            info = reg.get(cid) or created.get(cid) or {}
            if m := RETIRED.search(cid):
                continue
            if info.get("category") == "characters" and cid != BONE:
                desc = " ".join([cid, str(info.get("name") or ""), str(info.get("description") or "")])
                if kind == "clay_bonequinho":
                    errors.append(f"personagem '{name}': não misture outro modelo de personagem ({cid}) no bonequinho")
                elif re.search(r"\b(?:humano|humana|human|humanos|humanas)\b", desc.replace("_", " "), re.IGNORECASE):
                    errors.append(f"personagem '{name}': humano fora do padrão ({cid}); {MESSAGE}")
        declared = {k: ch[k] for k in ("rig", "rigSource", "model", "component", "componentId", "asset") if k in ch}
        m = RETIRED.search(json.dumps(declared, ensure_ascii=False))
        if m:
            errors.append(f"personagem '{name}': rig aposentado ({m.group(0)}); {MESSAGE}")

    for cid in mapped:
        component(cid, "componentMap")

    textures = data.get("texturesAndLighting") or {}
    if has_bone and isinstance(textures, dict):
        for t in textures.get("characterTextures") or []:
            for clause in re.split(r"[;,.]|\be\b", str(t)):
                if REALISTIC.search(clause) and not NEGATED.search(clause):
                    errors.append(f"texturesAndLighting.characterTextures: acabamento incompatível com massinha ({t}); {MESSAGE}")
                    break
    return list(dict.fromkeys(errors))


def check_delivery_standard(folder, deliverable, repo=REPO, require_story=None):
    slug = os.path.basename(os.path.abspath(folder))
    is_actual = os.path.dirname(os.path.abspath(folder)) == os.path.join(os.path.abspath(repo), "deliveries")
    if require_story is None:
        require_story = is_actual
    if is_actual and slug in historical(repo):
        return []
    fmt = str(deliverable.get("format") or "")
    is_3d = fmt.startswith("3d") or bool(re.search(r"(?:^|[-_])3d(?:[-_]|$)", slug))
    errors = []
    if require_story and (fmt == "2d-hyperframes" or fmt.startswith("2d")):
        errors.append(f"{slug}: novo vídeo precisa ser 3D no Blender")
    if not is_3d:
        return errors

    path = os.path.join(folder, "contracts", "story.json")
    if not os.path.isfile(path):
        if require_story:
            errors.append(f"{slug}: falta contracts/story.json para conferir o padrão char_clay_bonequinho_v1")
    else:
        try:
            story = read_json(path)
            errors.extend(f"{slug}: {e}" for e in check_story(story, repo))
        except (ValueError, TypeError, AttributeError) as e:
            errors.append(f"{slug}: contracts/story.json inválido ({e})")

    attribution = deliverable.get("characterAttribution")
    if attribution:
        m = RETIRED.search(json.dumps(attribution, ensure_ascii=False))
        text = json.dumps(attribution, ensure_ascii=False)
        if m or re.search(r"\b(?:Snow|Rain) Character Rig\b", text, re.IGNORECASE):
            errors.append(f"{slug}: characterAttribution indica rig aposentado; {MESSAGE}")

    for rel in ("contracts/acting-map.json", "scene-plan.json"):
        p = os.path.join(folder, rel)
        if not os.path.isfile(p):
            continue
        try:
            data = read_json(p)
        except ValueError as e:
            errors.append(f"{slug}: {rel} inválido ({e})")
            continue
        targets = []
        if rel.endswith("acting-map.json") and isinstance(data, dict):
            if data.get("schemaVersion") not in (None, "2.0"):
                errors.append(f"{slug}: mapa de atuação humano aposentado; {MESSAGE}")
            for sub in data.get("subjects") or []:
                if isinstance(sub, dict):
                    kind = sub.get("subjectKind")
                    if kind is not None and kind not in KINDS:
                        errors.append(f"{slug}: acting-map com personagem fora do padrão ({kind}); {MESSAGE}")
                    targets.append({k: sub[k] for k in
                                    ("component", "components", "componentId", "rig", "rigSource", "model", "asset", "subjectKind")
                                    if k in sub})
        elif isinstance(data, (dict, list)):
            targets = _structural(data)
        m = RETIRED.search(json.dumps(targets, ensure_ascii=False))
        if m:
            errors.append(f"{slug}: {rel} usa componente ou rig aposentado ({m.group(0)}); {MESSAGE}")
    return list(dict.fromkeys(errors))


def _structural(data):
    out = []
    if isinstance(data, dict):
        for k, v in data.items():
            if k.lower() in {"component", "components", "componentid", "component_id", "rig", "rigsource",
                             "asset", "charactercomponent", "character_component", "model"}:
                out.append(v)
            elif isinstance(v, (dict, list)):
                out.extend(_structural(v))
    elif isinstance(data, list):
        for v in data:
            out.extend(_structural(v))
    return out
