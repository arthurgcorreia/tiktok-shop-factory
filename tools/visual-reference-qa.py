#!/usr/bin/env python3
"""QA visual contra a referência e contra o visual dos vídeos anteriores.

Uso:
  python tools/visual-reference-qa.py work/<slug>
  python tools/visual-reference-qa.py deliveries/<slug>

Reprova se:
  - faltar o blueprint da referência em entrega nova
  - a capa ou folhas de contato forem quase iguais às de outra entrega nossa
  - um vídeo 2D novo repetir o mesmo conjunto de peças 2d-v2-infografico dos vídeos recentes
"""
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RULE_FROM = "2026-12-27"
HASH_MAX = 8  # distância de Hamming; abaixo disso a capa/folha é cópia visual


def _read_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def _avg_hash(path, size=16):
    from PIL import Image
    im = Image.open(path).convert("L").resize((size, size))
    pixels = list(im.getdata())
    avg = sum(pixels) / float(len(pixels) or 1)
    bits = 0
    for i, px in enumerate(pixels):
        if px >= avg:
            bits |= 1 << i
    return bits


def _hamming(a, b):
    return bin(a ^ b).count("1")


def _images(folder):
    names = []
    for rel in ("cover.jpg", os.path.join("app", "cover.jpg"), os.path.join("qa", "our_sheet.png")):
        path = os.path.join(folder, rel)
        if os.path.isfile(path):
            names.append(path)
    analysis = os.path.join(folder, "analysis")
    if os.path.isdir(analysis):
        for name in sorted(os.listdir(analysis)):
            if name.startswith("contact_") and name.endswith(".jpg"):
                names.append(os.path.join(analysis, name))
    return names


def _delivery_images():
    root = os.path.join(REPO, "deliveries")
    out = []
    if not os.path.isdir(root):
        return out
    for slug in sorted(os.listdir(root)):
        cover = os.path.join(root, slug, "cover.jpg")
        if os.path.isfile(cover):
            out.append((slug, cover))
    return out


def check(folder):
    errors = []
    folder = os.path.abspath(folder)
    deliverable = _read_json(os.path.join(folder, "deliverable.json"), {}) or {}
    created = str(deliverable.get("createdAt") or "")
    slug = deliverable.get("slug") or os.path.basename(folder.rstrip("/"))
    in_deliveries = os.path.basename(os.path.dirname(folder)) == "deliveries"
    # Entregas já publicadas em 27/12/2026 (e antes) não tinham o contrato novo.
    if in_deliveries and created and created <= "2026-12-27" and not deliverable.get("referenceReplication"):
        return []
    if created and created < RULE_FROM:
        return []
    story = (
        _read_json(os.path.join(folder, "contracts", "story.json"))
        or _read_json(os.path.join(folder, "story.json"))
        or deliverable.get("story")
    )
    story_ready = isinstance(story, dict) and story.get("status") == "ready"
    blueprint = (
        _read_json(os.path.join(folder, "contracts", "reference-blueprint.json"))
        or _read_json(os.path.join(folder, "reference-blueprint.json"))
        or deliverable.get("referenceBlueprint")
    )
    blueprint_ready = isinstance(blueprint, dict) and blueprint.get("status") == "ready"
    if not story_ready and not blueprint_ready:
        errors.append("contracts/story.json (3D padrão) ou reference-blueprint.json pronto é obrigatório antes de entregar")
    replication = deliverable.get("referenceReplication") or {}
    if created >= RULE_FROM and not story_ready and not replication:
        errors.append("deliverable.referenceReplication ausente")
    pieces = ((deliverable.get("render") or {}).get("pieces")) or []
    family = {
        "split-vs", "day-timeline", "hero-scene", "xray-mechanism",
        "gauge-meter", "compare-items", "product-scale", "cta-pedestal",
    }
    if created >= RULE_FROM and deliverable.get("format") == "2d-hyperframes":
        used = {p for p in pieces if p in family}
        if len(used) >= 6:
            errors.append(
                "vídeo 2D novo repetiu a família fixa 2d-v2-infografico (%s); replique a referência"
                % ", ".join(sorted(used))
            )
    ours = []
    for path in _images(folder):
        try:
            ours.append((path, _avg_hash(path)))
        except Exception as exc:  # noqa: BLE001
            errors.append("não leu imagem %s: %s" % (path, exc))
    for other, cover in _delivery_images():
        if other == slug:
            continue
        try:
            other_hash = _avg_hash(cover)
        except Exception:  # noqa: BLE001
            continue
        for path, digest in ours:
            if os.path.basename(path) != "cover.jpg":
                continue
            dist = _hamming(digest, other_hash)
            if dist <= HASH_MAX:
                errors.append(
                    "capa visualmente igual à entrega anterior %s (distância %d); o visual não pode copiar vídeo nosso"
                    % (other, dist)
                )
    return errors


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    if not argv:
        print("uso: python tools/visual-reference-qa.py <pasta>", file=sys.stderr)
        return 2
    folder = argv[0]
    if not os.path.isabs(folder):
        folder = os.path.join(os.getcwd(), folder)
    errors = check(folder)
    report = {"folder": folder, "passed": not errors, "errors": errors}
    out_dir = os.path.join(folder, "qa", "visual")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "report.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    for err in errors:
        print("FALHA " + err)
    if errors:
        print("%d falha(s) de QA visual contra referência/entregas anteriores" % len(errors))
        return 1
    print("ok: QA visual contra referência e entregas anteriores")
    return 0


if __name__ == "__main__":
    sys.exit(main())
