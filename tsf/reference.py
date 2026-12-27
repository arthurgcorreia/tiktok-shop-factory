"""Link do vídeo de referência do TikTok usado na postagem.

Desde 26/12/2026 o Arthur abre esse vídeo para adicionar o produto exato pela
cesta amarela. Pesquisar pelo nome do produto traz itens diferentes.
"""
import re

# vt/vm curto, página /video/<id> ou /v/<id>. Página de produto (/view/product) não vale.
TIKTOK_VIDEO_RE = re.compile(
    r"^https?://(?:"
    r"(?:vt|vm)\.tiktok\.com/[A-Za-z0-9]+/?"
    r"|(?:www\.|m\.)?tiktok\.com/@[^/\s]+/video/\d+"
    r"|(?:www\.|m\.)?tiktok\.com/v/\d+"
    r")(?:[/?#].*)?$",
    re.IGNORECASE,
)

REFERENCE_REQUIRED_FROM = "2026-12-27"


def is_tiktok_video_url(value):
    text = str(value or "").strip()
    return bool(text) and bool(TIKTOK_VIDEO_RE.match(text))


def _clean_url(value):
    text = str(value or "").strip()
    if not text:
        return ""
    # Corta query de rastreio, preserva o caminho do vídeo.
    if "?" in text and is_tiktok_video_url(text.split("?", 1)[0]):
        text = text.split("?", 1)[0]
    if text.endswith("/") and "tiktok.com/@" in text:
        text = text.rstrip("/")
    return text


def extract_tiktok_reference(*sources):
    """Devolve o primeiro URL de vídeo do TikTok encontrado nas fontes."""
    for source in sources:
        found = _from_value(source)
        if found:
            return found
    return None


def _from_value(value):
    if value is None:
        return None
    if isinstance(value, str):
        url = _clean_url(value)
        return url if is_tiktok_video_url(url) else None
    if isinstance(value, dict):
        for key in ("referenceUrl", "resolved", "url", "link", "reference", "source_short", "webpage_url"):
            found = _from_value(value.get(key))
            if found:
                return found
        return None
    if isinstance(value, (list, tuple)):
        for item in value:
            found = _from_value(item)
            if found:
                return found
    return None


def reference_required(created_at):
    raw = str(created_at or "").strip()
    if not raw:
        return True
    return raw[:10] >= REFERENCE_REQUIRED_FROM
