"""Link opcional do áudio/som reutilizado no TikTok.

Desde 28/12/2026 a entrega pode gravar `audioUrl` (e `audioLabel`) quando o
vídeo usa um som do TikTok que o Arthur precisa abrir na hora de postar.
Entrega sem esses campos continua válida.
"""
import re

from tsf.reference import is_tiktok_video_url

# Página de som (/music/...), atalho vt/vm/t, ou o vídeo de onde o som sai.
TIKTOK_AUDIO_RE = re.compile(
    r"^https?://(?:"
    r"(?:vt|vm)\.tiktok\.com/[A-Za-z0-9]+/?"
    r"|(?:www\.|m\.)?tiktok\.com/t/[A-Za-z0-9]+/?"
    r"|(?:www\.|m\.)?tiktok\.com/music/[^/\s?#]+"
    r"|(?:www\.|m\.)?tiktok\.com/@[^/\s]+/video/\d+"
    r"|(?:www\.|m\.)?tiktok\.com/v/\d+"
    r")(?:[/?#].*)?$",
    re.IGNORECASE,
)

AUDIO_KEYS = ("audioUrl", "audio_url", "soundUrl", "musicUrl", "url", "link")
LABEL_KEYS = ("audioLabel", "audio_label", "soundName", "musicTitle")


def is_tiktok_audio_url(value):
    text = str(value or "").strip()
    return bool(text) and bool(TIKTOK_AUDIO_RE.match(text))


def _clean_url(value):
    text = str(value or "").strip()
    if not text:
        return ""
    if "?" in text:
        head = text.split("?", 1)[0]
        if is_tiktok_audio_url(head) or is_tiktok_video_url(head):
            text = head
    if text.endswith("/") and ("tiktok.com/@" in text or "/music/" in text or "/t/" in text):
        text = text.rstrip("/")
    return text


def extract_tiktok_audio(*sources):
    """Devolve o primeiro URL de áudio/som do TikTok encontrado nas fontes."""
    for source in sources:
        found = _from_value(source)
        if found:
            return found
    return None


def extract_audio_label(*sources):
    for source in sources:
        found = _label_from_value(source)
        if found:
            return found
    return None


def _from_value(value):
    if value is None:
        return None
    if isinstance(value, str):
        url = _clean_url(value)
        return url if is_tiktok_audio_url(url) else None
    if isinstance(value, dict):
        for key in AUDIO_KEYS:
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


def _label_from_value(value):
    if value is None:
        return None
    if isinstance(value, str):
        text = value.strip()
        return text or None
    if isinstance(value, dict):
        for key in LABEL_KEYS:
            found = _label_from_value(value.get(key))
            if found:
                return found
        return None
    return None


def audio_fields_from(*sources):
    """Monta o par opcional (audioUrl, audioLabel) a partir das fontes."""
    url = extract_tiktok_audio(*sources)
    label = extract_audio_label(*sources) if url else None
    return url, label


def validate_optional_audio(audio_url, audio_label=None, where="entrega"):
    """Lista de erros. Campos ausentes passam (retrocompatível)."""
    errors = []
    raw_url = "" if audio_url is None else str(audio_url).strip()
    raw_label = "" if audio_label is None else str(audio_label).strip()
    if audio_url is not None and raw_url == "":
        errors.append("%s: audioUrl vazio (omita o campo ou preencha um link do TikTok)" % where)
    elif raw_url and not is_tiktok_audio_url(raw_url):
        errors.append("%s: audioUrl inválido (%s)" % (where, raw_url))
    if audio_label is not None and raw_label == "":
        errors.append("%s: audioLabel vazio (omita o campo ou preencha o nome do som)" % where)
    if raw_label and not raw_url:
        errors.append("%s: audioLabel sem audioUrl" % where)
    return errors
