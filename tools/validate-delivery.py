#!/usr/bin/env python3
"""Valida pastas deliveries/<slug>/ (arquivos do app). Não exige o master video.mp4.

Uso:
  python tools/validate-delivery.py                  # todas as entregas
  python tools/validate-delivery.py deliveries/foo   # uma pasta
  python tools/validate-delivery.py --changed        # só o que o git marcou
"""
import json
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REQUIRED = ("video-web.mp4", "cover.jpg", "card.json", "deliverable.json")
FIXED_HOOKS = (
    "eu sei que você",
    "eu sei que voce",
    "eu sei que, quando você se olha no espelho",
)
CSI_MARKERS = (
    "creator search insights",
    "creatorsearchinsights",
)


def _legacy():
    path = os.path.join(REPO, "deliveries", "LEGACY_SLUGS.txt")
    slugs = set()
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if line and not line.startswith("#"):
                    slugs.add(line)
    return slugs


def _load(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def _changed_delivery_dirs():
    cmds = [
        ["git", "diff", "--name-only", "--cached"],
        ["git", "diff", "--name-only"],
        ["git", "diff", "--name-only", "origin/main...HEAD"],
    ]
    names = set()
    for cmd in cmds:
        try:
            out = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, encoding="utf-8")
        except OSError:
            continue
        if out.returncode == 0:
            names.update(line.strip() for line in out.stdout.splitlines() if line.strip())
    dirs = set()
    for name in names:
        parts = name.replace("\\", "/").split("/")
        if len(parts) >= 3 and parts[0] == "deliveries" and parts[1] not in ("LEGACY_SLUGS.txt", "index.json"):
            dirs.add(os.path.join(REPO, "deliveries", parts[1]))
    return sorted(dirs)


def check_delivery(folder):
    errors = []
    folder = os.path.abspath(folder)
    slug = os.path.basename(folder)
    if not os.path.isdir(folder):
        return ["pasta inexistente: %s" % folder]
    for name in REQUIRED:
        path = os.path.join(folder, name)
        if not os.path.isfile(path):
            errors.append("%s: falta %s" % (slug, name))
        elif os.path.getsize(path) <= 0:
            errors.append("%s: %s vazio" % (slug, name))
    web = os.path.join(folder, "video-web.mp4")
    if os.path.isfile(web) and os.path.getsize(web) > 8 * 1024 * 1024 and slug not in _legacy():
        errors.append("%s: video-web.mp4 > 8 MB" % slug)
    card, deliverable = {}, {}
    try:
        if os.path.isfile(os.path.join(folder, "card.json")):
            card = _load(os.path.join(folder, "card.json"))
    except json.JSONDecodeError:
        errors.append("%s: card.json inválido" % slug)
    try:
        if os.path.isfile(os.path.join(folder, "deliverable.json")):
            deliverable = _load(os.path.join(folder, "deliverable.json"))
    except json.JSONDecodeError:
        errors.append("%s: deliverable.json inválido" % slug)
    for key in ("id", "video", "cover", "caption"):
        if key == "id":
            if not (card.get("id") or card.get("slug")):
                errors.append("%s: card.json sem id" % slug)
        elif not str(card.get(key) or "").strip():
            errors.append("%s: card.json sem %s" % (slug, key))
    # productName/cartCta continuam no card antigo e no QA interno; o app de postagem
    # desde 26/12/2026 usa vídeo, capa, legenda e o link do vídeo de referência.
    sys.path.insert(0, REPO)
    from tsf.audio_link import validate_optional_audio
    from tsf.reference import extract_tiktok_reference, is_tiktok_video_url, reference_required
    ref = extract_tiktok_reference(
        card.get("referenceUrl"),
        deliverable.get("referenceUrl"),
        deliverable.get("reference"),
    )
    created = str(deliverable.get("createdAt") or "")
    if ref and not is_tiktok_video_url(ref):
        errors.append("%s: referenceUrl inválido (%s)" % (slug, ref))
    if reference_required(created) and slug not in _legacy():
        if not ref:
            errors.append("%s: card.json sem referenceUrl do TikTok" % slug)
        elif str(card.get("referenceUrl") or "").strip() and not is_tiktok_video_url(card.get("referenceUrl")):
            errors.append("%s: card.json referenceUrl não é vídeo do TikTok" % slug)
        elif not str(card.get("referenceUrl") or "").strip():
            errors.append("%s: card.json sem referenceUrl do TikTok" % slug)
    errors.extend(
        validate_optional_audio(
            card.get("audioUrl") if "audioUrl" in card else deliverable.get("audioUrl"),
            card.get("audioLabel") if "audioLabel" in card else deliverable.get("audioLabel"),
            where=slug,
        )
    )
    if "audioUrl" in deliverable or "audioLabel" in deliverable:
        errors.extend(validate_optional_audio(deliverable.get("audioUrl"), deliverable.get("audioLabel"), where=slug + " deliverable.json"))
    if str(card.get("audioUrl") or "").strip() and str(deliverable.get("audioUrl") or "").strip():
        if str(card.get("audioUrl")).strip() != str(deliverable.get("audioUrl")).strip():
            errors.append("%s: audioUrl do card.json diverge do deliverable.json" % slug)
    # searchTerm em card antigo é retrocompatível; entrega nova não exige.
    sys.path.insert(0, os.path.join(REPO, "tools"))
    from importlib.machinery import SourceFileLoader
    cover_mod = SourceFileLoader("validate_cover", os.path.join(REPO, "tools", "validate-cover.py")).load_module()
    cover_errs, _ = cover_mod.check_cover(folder)
    errors.extend("%s: %s" % (slug, e) for e in cover_errs)
    from tsf import aura_rules
    try:
        errors.extend("%s: %s" % (slug, e) for e in aura_rules.check_deliverable(folder, deliverable))
    except (TypeError, ValueError, AttributeError) as exc:
        errors.append("%s: metadados Aura Drop inválidos (%s)" % (slug, exc))
    legacy = slug in _legacy()
    if not legacy:
        deliverable_scan = {k: v for k, v in deliverable.items() if k != "retentionReport"}
        blob = " ".join([
            str(card.get("caption") or ""),
            str(deliverable.get("caption") or ""),
            str(deliverable.get("script") or ""),
            json.dumps(deliverable_scan, ensure_ascii=False),
        ]).lower()
        for hook in FIXED_HOOKS:
            if hook in blob:
                errors.append("%s: gancho fixo proibido (%s)" % (slug, hook))
                break
        if any(m in blob for m in CSI_MARKERS):
            errors.append("%s: Creator Search Insights não entra em entrega nova" % slug)
        if "searchTerm" in card and not str(card.get("searchTerm") or "").strip():
            errors.append("%s: searchTerm vazio no card.json" % slug)
        notes = str(deliverable.get("coverNotes") or "").strip()
        if len(notes) < 24:
            errors.append("%s: coverNotes obrigatório em entrega nova" % slug)
        sys.path.insert(0, os.path.join(REPO, "tools"))
        from importlib.machinery import SourceFileLoader
        vis = SourceFileLoader("visual_reference_qa", os.path.join(REPO, "tools", "visual-reference-qa.py")).load_module()
        errors.extend("%s: %s" % (slug, e) for e in vis.check(folder))
    emap_path = os.path.join(folder, "element-map.json")
    is_2d = str(deliverable.get("format") or "") == "2d-hyperframes"
    if os.path.isfile(emap_path) or (is_2d and created >= "2026-12-30" and slug not in _legacy()):
        if not os.path.isfile(emap_path):
            errors.append("%s: entrega 2D nova sem element-map.json" % slug)
        else:
            vproc = subprocess.run(
                [sys.executable, os.path.join(REPO, "tools", "validate-element-map.py"), emap_path],
                capture_output=True, text=True, encoding="utf-8",
            )
            if vproc.returncode != 0:
                errors.append("%s: element-map.json inválido (%s)" % (slug, (vproc.stdout + vproc.stderr).strip()))
    # Desde 30/12/2026 (02:37 BRT, pedido do Arthur):
    # (1) /watch obrigatório com artefato qa/watch-review.md e VEREDITO: APROVADO
    # (2) Em entregas 3D novas, produto SOMENTE por imagens oficiais originais (proibido vídeo de produto)
    V4_CUTOFF = "2026-12-30T05:30"
    is_new_v4 = (not legacy) and (created >= V4_CUTOFF)
    watch_review = os.path.join(folder, "qa", "watch-review.md")
    if is_new_v4:
        if not os.path.isfile(watch_review):
            errors.append("%s: falta qa/watch-review.md (revisão crítica obrigatória via /watch)" % slug)
        else:
            wr_txt = open(watch_review, encoding="utf-8").read()
            if len(wr_txt.strip()) < 120:
                errors.append("%s: qa/watch-review.md muito curto para revisão crítica real" % slug)
            if "VEREDITO: APROVADO" not in wr_txt.upper():
                errors.append("%s: qa/watch-review.md sem 'VEREDITO: APROVADO'" % slug)
            if "VEREDITO: REPROVADO" in wr_txt.upper():
                errors.append("%s: qa/watch-review.md reprovado (corrigir antes de entregar)" % slug)
    is_3d = str(deliverable.get("format") or "").startswith("3d") or ("-3d-" in slug)
    if is_new_v4 and is_3d:
        import re as _re
        _vid_re = _re.compile(r"\.(mp4|mov|webm|mkv|avi|m4v)(\?|$)", _re.IGNORECASE)
        p_sources = deliverable.get("productMediaSources") or []
        story_p = os.path.join(folder, "contracts", "story.json")
        if os.path.isfile(story_p):
            try:
                p_sources = list(p_sources) + list((_load(story_p).get("product") or {}).get("realMediaSources") or [])
            except Exception:
                pass
        for ps in p_sources:
            if _vid_re.search(str(ps or "")):
                errors.append("%s: entrega 3D usa vídeo de produto (%s) — PROIBIDO (use apenas imagens oficiais originais)" % (slug, ps))
    # Regra 2.0.7: entregas novas precisam de CTA gritada e mapa sem repeticao.
    exempt_path = os.path.join(REPO, "config", "deliveries_before_variety_cta_20270101.json")
    exempt = set()
    if os.path.isfile(exempt_path):
        try:
            exempt = set((_load(exempt_path) or {}).get("slugs") or [])
        except Exception:
            exempt = set()
    is_delivery_dir = os.path.basename(os.path.dirname(os.path.abspath(folder))) == "deliveries"
    if is_3d and not (is_delivery_dir and slug in exempt):
        if REPO not in sys.path:
            sys.path.insert(0, REPO)
        from tsf.variety_cta import check_cta, check_camera_variety, check_clip_repeats
        story_p = os.path.join(folder, "contracts", "story.json")
        if os.path.isfile(story_p):
            try:
                story = _load(story_p) or {}
            except Exception:
                story = {}
            errors.extend("%s: %s" % (slug, e) for e in check_cta(story.get("cta"), "story.json"))
        else:
            errors.append("%s: falta contracts/story.json para conferir a CTA gritada (AGENTS.md 2.0.7)" % slug)
        am_p = os.path.join(folder, "contracts", "acting-map.json")
        if os.path.isfile(am_p):
            try:
                am = _load(am_p) or {}
            except Exception:
                am = {}
            beats = am.get("beats") or []
            errors.extend("%s: %s" % (slug, e) for e in check_camera_variety(beats))
            errors.extend("%s: %s" % (slug, e) for e in check_clip_repeats(beats))
        script_p = os.path.join(folder, "contracts", "script.json")
        if os.path.isfile(script_p):
            from tsf.variety_cta import check_script_cta
            try:
                script = _load(script_p) or {}
            except Exception:
                script = {}
            errors.extend("%s: %s" % (slug, e) for e in check_script_cta(script, "script.json"))
    # Feedback do Arthur em 01/01/2027: somente entregas novas; histórico permanece válido.
    from tsf.replacement import historical, validate_replacements
    is_actual = os.path.dirname(folder) == os.path.join(os.path.abspath(REPO), "deliveries")
    if not (is_actual and slug in historical(REPO)):
        from tsf.character_standard import check_delivery_standard
        errors.extend(check_delivery_standard(folder, deliverable, repo=REPO))
        if is_actual and "replaces" in deliverable:
            errors.extend(validate_replacements(REPO, slug, deliverable))
        from tsf.skeletal_coverage import check_narration_coverage, check_skeletal_living_beings_map, is_before_208
        if not (is_actual and is_before_208(REPO, slug)):
            am_path = os.path.join(folder, "contracts", "acting-map.json")
            if os.path.isfile(am_path):
                try:
                    am_data = json.loads(open(am_path, encoding="utf-8").read())
                    if isinstance(am_data, dict) and am_data.get("schemaVersion") == "2.0":
                        errors.extend(f"{slug}: {e}" for e in check_skeletal_living_beings_map(am_data))
                        errors.extend(f"{slug}: {e}" for e in check_narration_coverage(am_data))
                except Exception as exc:
                    errors.append(f"{slug}: acting-map.json inválido ({exc})")
        from tsf.style_selection import check_delivery_style_choice, is_before_209
        if is_3d and not (is_actual and is_before_209(REPO, slug)):
            errors.extend(check_delivery_style_choice(folder, repo=REPO))
    return errors


def iter_deliveries():
    root = os.path.join(REPO, "deliveries")
    if not os.path.isdir(root):
        return
    for name in sorted(os.listdir(root)):
        path = os.path.join(root, name)
        if os.path.isdir(path):
            yield path


def main(argv=None):
    argv = list(argv if argv is not None else sys.argv[1:])
    if argv == ["--changed"]:
        folders = _changed_delivery_dirs()
        if not folders:
            print("ok: nenhuma entrega modificada")
            return 0
    elif argv:
        folders = [a if os.path.isabs(a) else os.path.join(REPO, a) for a in argv]
    else:
        folders = list(iter_deliveries())
    errors = []
    for folder in folders:
        # Pasta removida do git (ex.: v1 substituída por v2) não é uma entrega a conferir.
        if not os.path.isdir(folder) and argv == ["--changed"]:
            continue
        errors.extend(check_delivery(folder))
    for err in errors:
        print("FALHA " + err)
    if errors:
        print("%d falha(s) nas entregas" % len(errors))
        return 1
    print("ok: %d entrega(s) conferida(s)" % len(folders))
    return 0


if __name__ == "__main__":
    sys.exit(main())
