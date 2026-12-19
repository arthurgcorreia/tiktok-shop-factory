#!/usr/bin/env python3
"""Valida cover.jpg: 1080x1920, até 300 KB, contraste e (em entrega nova) capa deliberada.

Uso: python tools/validate-cover.py <pasta>
Entregas listadas em deliveries/LEGACY_SLUGS.txt só precisam existir, ter tamanho e dimensão.
"""
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAX_BYTES = 300 * 1024
MIN_CONTRAST = 28.0


def _legacy_slugs():
    path = os.path.join(REPO, "deliveries", "LEGACY_SLUGS.txt")
    slugs = set()
    if not os.path.isfile(path):
        return slugs
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line and not line.startswith("#"):
                slugs.add(line)
    return slugs


def _slug_of(folder):
    return os.path.basename(os.path.abspath(folder).rstrip(os.sep))


def _is_legacy(folder, deliverable):
    slug = (deliverable or {}).get("slug") or _slug_of(folder)
    if slug in _legacy_slugs():
        return True
    created = str((deliverable or {}).get("createdAt") or "")
    return bool(created) and created < "2026-12-20" and slug in _legacy_slugs()


def _luma_stats(path):
    try:
        from PIL import Image
        import statistics
    except ImportError:
        return None
    im = Image.open(path).convert("L")
    im.thumbnail((270, 480))
    pixels = list(im.getdata())
    if not pixels:
        return 0.0, 0.0
    mean = sum(pixels) / len(pixels)
    contrast = statistics.pstdev(pixels)
    return mean, contrast


def check_cover(folder, strict=None):
    errors, warns = [], []
    folder = os.path.abspath(folder)
    cover = os.path.join(folder, "cover.jpg")
    deliverable = {}
    dpath = os.path.join(folder, "deliverable.json")
    if os.path.isfile(dpath):
        try:
            deliverable = json.load(open(dpath, encoding="utf-8"))
        except json.JSONDecodeError:
            errors.append("deliverable.json inválido")
    if strict is None:
        strict = not _is_legacy(folder, deliverable)
    if not os.path.isfile(cover):
        return ["cover.jpg ausente"], warns
    size = os.path.getsize(cover)
    if size > MAX_BYTES:
        errors.append("cover.jpg ≤ 300 KB (tem %d KB)" % (size // 1024))
    if size < 8_000:
        errors.append("cover.jpg pequeno demais para uma capa 9:16")
    try:
        from PIL import Image
        im = Image.open(cover)
        w, h = im.size
        if (w, h) != (1080, 1920):
            errors.append("cover.jpg 1080x1920 (tem %dx%d)" % (w, h))
        if im.format not in ("JPEG", "JPG"):
            errors.append("cover.jpg precisa ser JPEG")
    except ImportError:
        warns.append("Pillow ausente: pulei dimensão/contraste da capa")
    except Exception as exc:  # noqa: BLE001
        errors.append("cover.jpg ilegível: %s" % exc)
        return errors, warns
    stats = _luma_stats(cover)
    if stats:
        mean, contrast = stats
        if contrast < MIN_CONTRAST:
            msg = "cover.jpg com pouco contraste (desvio %.1f, mínimo %.0f)" % (contrast, MIN_CONTRAST)
            (errors if strict else warns).append(msg)
        if mean < 18 or mean > 240:
            msg = "cover.jpg clara/escura demais (média %.0f)" % mean
            (errors if strict else warns).append(msg)
    if strict:
        notes = str(deliverable.get("coverNotes") or "").strip()
        if len(notes) < 24:
            errors.append("entrega nova: coverNotes descreve a composição deliberada da capa (docs/CAPA_PADRAO.md)")
        blob = " ".join([
            notes.lower(),
            str(deliverable.get("caption") or "").lower(),
            json.dumps(deliverable.get("prerenderNotes") or {}, ensure_ascii=False).lower(),
        ])
        if "frame cru" in blob or "texto jogado" in blob:
            errors.append("capa não pode ser frame cru com texto jogado por cima")
    return errors, warns


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    if not argv:
        print("uso: validate-cover.py <pasta>", file=sys.stderr)
        return 2
    errors, warns = check_cover(argv[0])
    for w in warns:
        print("AVISO " + w)
    for e in errors:
        print("FALHA " + e)
    if errors:
        print("%d falha(s) na capa" % len(errors))
        return 1
    print("ok: cover.jpg")
    return 0


if __name__ == "__main__":
    sys.exit(main())
