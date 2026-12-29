"""Formatos de edição e janela de revelação do produto real.

O explicador que replica a referência continua revelando o produto em 65–85%.
Os formatos virais de 28/12/2026 (desfecho no drop e vídeo de surpresa)
revelam o produto no drop ou na virada, ainda só com foto ou vídeo original.
"""

EDIT_FORMATS = ("reference", "drop-aura", "surprise-reveal")
DROP_FORMATS = frozenset({"drop-aura", "surprise-reveal"})

# Explicador / replicação: produto no terço final.
REFERENCE_REVEAL = (0.65, 0.85)
# Drop e surpresa: o produto entra no pico, sem cravar um percentual único.
DROP_REVEAL = (0.28, 0.88)

REFERENCE_DURATION = (45.0, 60.5)
DROP_DURATION = (25.0, 90.0)


def normalize_edit_format(value):
    raw = str(value or "").strip().lower().replace("_", "-")
    aliases = {
        "": "reference",
        "referencia": "reference",
        "reference": "reference",
        "explainer": "reference",
        "3d": "reference",
        "2d": "reference",
        "drop": "drop-aura",
        "drop-aura": "drop-aura",
        "aura": "drop-aura",
        "phonk": "drop-aura",
        "surprise": "surprise-reveal",
        "surprise-reveal": "surprise-reveal",
        "surpresa": "surprise-reveal",
    }
    return aliases.get(raw, raw if raw in EDIT_FORMATS else "reference")


def edit_format_of(*sources):
    for source in sources:
        if source is None:
            continue
        if isinstance(source, dict):
            for key in ("editFormat", "viralFormat", "edit_format"):
                if source.get(key):
                    return normalize_edit_format(source.get(key))
        else:
            text = str(source).strip()
            if text:
                return normalize_edit_format(text)
    return "reference"


def is_drop_format(value):
    return normalize_edit_format(value) in DROP_FORMATS


def product_reveal_window(edit_format):
    return DROP_REVEAL if is_drop_format(edit_format) else REFERENCE_REVEAL


def duration_window(edit_format, default_min=45.0, default_max=60.0):
    if is_drop_format(edit_format):
        return DROP_DURATION
    return (float(default_min), float(default_max) + 0.5)


def reveal_ok(pct, edit_format):
    try:
        value = float(pct)
    except (TypeError, ValueError):
        return False
    lo, hi = product_reveal_window(edit_format)
    return lo <= value <= hi


def reveal_error(pct, edit_format):
    lo, hi = product_reveal_window(edit_format)
    try:
        shown = "%.0f%%" % (float(pct) * 100)
    except (TypeError, ValueError):
        shown = str(pct)
    if is_drop_format(edit_format):
        return (
            "produto real entra em %s (formato %s: revele no drop/virada, janela %.0f–%.0f%%)"
            % (shown, normalize_edit_format(edit_format), lo * 100, hi * 100)
        )
    return "produto real entra em %s (precisa 65–85%%, alvo 75%%): mude productShotId/startWord" % shown


def faithful_timing(source):
    """Tempo fiel à referência: duração e entrada do produto registradas na decupagem."""
    t = (source or {}).get("followReferenceTiming")
    if not isinstance(t, dict):
        return None
    try:
        d = float(t["durationS"])
        r = float(t["productRevealPct"])
    except (KeyError, TypeError, ValueError):
        return None
    ref = str(t.get("referenceUrl") or "")
    if 25.0 <= d <= 90.0 and 0.0 <= r <= 1.0 and "tiktok.com/" in ref:
        return d, r
    return None
