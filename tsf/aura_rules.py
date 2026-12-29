"""Regras do formato Aura Drop Phonk: somente música, edição na batida e texto adaptado (AGENTS.md › 2.5)."""
import json
import math
import os
import re
import sys
import unicodedata
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

# Entregas anteriores a 29/12/2026 10:02 BRT. Não reprocessar vídeos já entregues.
LEGACY_AURA_SLUGS = frozenset({
    "body-splash-goat-rengoku-aura-v1",
    "capacete-peels-urb2-mandaloriano-aura-v1",
    "capacete-peels-urb2-mandaloriano-aura-v2",
    "carregador-magsafe-inducao-aura-v1",
    "climatizador-elgin-smart-aang-aura-v1",
    "facas-laminas-caos-aura-v1",
    "principia-antiacne-doutor-estranho-aura-v1",
    "ventilador-mondial-subzero-aura-v1",
})

AUDIO_EXT = {".wav", ".mp3", ".m4a", ".aac", ".ogg", ".oga", ".flac", ".opus", ".wma", ".aiff", ".aif"}
MAX_TEXT = 70
EFFECT_TYPES = {
    "flash", "exposure-flash", "white-flash", "shake", "camera-shake",
    "zoom", "punch-in", "zoom-in", "zoom-out", "speed-ramp", "chromatic-aberration",
}

BANNED_TEXT = [
    (r"\b(nao|nunca)\s+(clica|clique|cliquem|toca|toque|abra|abre|compra|compre|olha|olhe)\b", "desafio genérico de não clicar"),
    (r"\bse\s+(voce\s+)?(nao\s+)?(aguenta|aguentar|aguente|tiver\s+coragem|tem\s+coragem|for\s+corajoso|e\s+corajoso|for\s+homem|e\s+homem)\b", "desafio genérico"),
    (r"\bnao\s+e\s+(pra|para)\s+qualquer\s+um\b|\b(so|somente|apenas)\s+(pra|para)\s+(os\s+|as\s+)?(fortes|corajosos|bravos|escolhidos|poucos)\b", "desafio genérico"),
    (r"\b(duvido|aposto)\s+(que\s+)?(voce|vc)\b|\b(voce|vc)\s+(nao\s+)?(vai\s+)?aguenta\b|\btem\s+coragem\b|\bdesafio\b", "desafio genérico"),
    (r"\bcarrinhos?\b|\bcesta\s+(amarela|laranja)\b", "chamada genérica para o carrinho"),
    (r"\bquem\s+(esta|ta)\s+falando\b", "frase genérica"),
    (r"\b(esse|este|essa|esta)\s+\w+\s+(e|possui|tem|faz|funciona|oferece|remove|limpa|corta|vem)\b", "explicação do produto"),
    (r"\b(feito|feita)\s+(de|em|com)\b|\baco\s+inoxidavel\b|\b(especificacoes|beneficios|caracteristicas|como\s+funciona)\b", "explicação do produto"),
    (r"^(voce precisa( disso| desse produto)?|precisa disso|olha isso|olhe isso|veja isso|faca isso|pega o seu|pega logo|corra|corre|clica aqui|clique aqui|link aqui|compre agora|compra agora|compre ja|garanta o seu|imperdivel|incrivel|aura|maxima aura|prepare se para o drop)$", "frase genérica sem público específico"),
]


def normalize(text):
    t = unicodedata.normalize("NFKD", str(text or "").lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def text_errors(text):
    if not isinstance(text, str) or not text.strip():
        return ["texto central ausente"]
    errs = []
    size = len(text.strip())
    if size < 6 or size > MAX_TEXT:
        errs.append(f"texto central deve ter de 6 a {MAX_TEXT} caracteres (tem {size})")
    n = normalize(text)
    seen = set()
    for pattern, reason in BANNED_TEXT:
        if re.search(pattern, n) and reason not in seen:
            seen.add(reason)
            errs.append(
                f"texto central proibido ({reason}): \"{text.strip()}\". "
                "Adapte ao público e ao uso do produto, ex.: \"Se seu pai gosta de churrasco, você tem que fazer isso\""
            )
    return errs


def catalog():
    with open(REPO / "config" / "aura_phonk_tracks.json", encoding="utf-8") as f:
        return json.load(f)["tracks"]


def find_track(*, track_id=None, audio_url=None):
    for t in catalog():
        if track_id and t.get("id") == track_id:
            return t
        if not track_id and audio_url and str(audio_url).strip() == t.get("audioUrl"):
            return t
    return None


def is_aura(d):
    if not isinstance(d, dict):
        return False
    for k in ("editFormat", "viralFormat", "edit_format"):
        if d.get(k):
            return str(d[k]).strip().lower().replace("_", "-") in {"drop-aura", "drop", "aura", "phonk"}
    return False


def is_legacy(d, folder=None):
    slug = str((d or {}).get("slug") or "")
    if folder is not None:
        p = Path(folder).resolve()
        if p.parent.name == "deliveries":
            return p.name in LEGACY_AURA_SLUGS and (not slug or slug == p.name)
        if not slug:
            slug = p.name
    return slug in LEGACY_AURA_SLUGS


def applies(d, folder=None):
    return is_aura(d) and not is_legacy(d, folder)


def _key(k):
    return re.sub(r"[^a-z0-9]", "", normalize(k))


FORBIDDEN_KEYS = {
    "sfx", "sfxlayer", "sfxlayers", "sfxfile", "sfxfiles", "sfxplan", "sfxcue", "sfxcues",
    "sfxevents", "sfxtrack", "sfxtracks", "sfxaudio", "sfxcount", "sfxtimeline",
    "soundeffect", "soundeffects", "soundfx", "fxaudio", "audioeffects", "audiofx",
    "efeitosonoro", "efeitossonoros", "efeitosdesom",
    "narration", "narrationfile", "narrationaudio", "narrationpath", "voiceover",
    "voicefile", "voiceaudio", "voicepath", "voicefiles", "voiceaudiofile", "voicesegments",
    "narracao", "originalaudio", "clipaudio", "sourceaudio", "ambience", "ambientaudio",
}
AUDIO_ROLES = {
    "sfx", "soundeffect", "soundeffects", "fx", "foley", "whoosh", "swoosh", "swish", "riser",
    "impact", "boom", "hit", "braam", "voice", "voiceover", "narration", "narracao", "speech",
    "dialogue", "tts", "ambient", "ambience", "originalaudio",
}
SFX_PATH = re.compile(
    r"(^|[/_.\-\s])(sfx|sound[-_ ]?effects?|sound[-_ ]?library|efeitos?[-_ ]sonoros?|"
    r"whoosh(es)?|swoosh|swish|risers?|impacts?|boom(s)?|hits?|braams?|foley|"
    r"narration|narracao|voiceover|voice|vo|vo[-_]offset)(?=$|[/_.\-\s0-9])",
    re.I,
)

# Descrições, pesquisa e referência não são camadas de áudio da edição.
SKIP_KEYS = {
    "referenceBlueprint", "reference", "research", "searchTermEvidence", "retentionReport",
    "caption", "coverNotes", "hashtagCounts", "photos",
}


def _is_audio_file(s):
    return isinstance(s, str) and Path(s.split("?")[0]).suffix.lower() in AUDIO_EXT


def _sfx_path(s):
    return isinstance(s, str) and bool(SFX_PATH.search(unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()))


def _present(v):
    if v is None or v is False:
        return False
    if isinstance(v, (int, float)):
        return v != 0
    if isinstance(v, str):
        return v.strip().lower() not in {"", "none", "nenhum", "nenhuma", "false", "disabled", "off", "no", "nao", "não"}
    if isinstance(v, dict):
        return any(_present(x) for x in v.values())
    if isinstance(v, (list, tuple)):
        return any(_present(x) for x in v)
    return bool(v)


def scan_audio_metadata(obj, where="deliverable"):
    """Retorna camadas, arquivos ou marcas de SFX/voz encontrados nos metadados."""
    found = []

    def walk(v, path, parent=""):
        if isinstance(v, dict):
            for k, x in v.items():
                p = f"{path}.{k}"
                if k in SKIP_KEYS or (path == "deliverable" and k == "referenceReplication"):
                    continue
                nk = _key(k)
                if nk == "sfxprofile":
                    if _present(x) and str(x).strip().lower() not in {"music-only", "music_only"}:
                        found.append(f"{p} = {x}")
                    continue
                if nk in {"sfxtimelineplaced", "sfxlayerstandard"}:
                    if _present(x):
                        found.append(f"{p} = {x}")
                    continue
                if nk in FORBIDDEN_KEYS or nk.startswith("sfx") or nk.startswith("soundeffect") or nk.startswith("efeitosonoro"):
                    if _present(x):
                        found.append(p)
                        continue
                if nk == "voice" and _present(x):
                    if isinstance(x, dict):
                        if x.get("narration") is True:
                            found.append(p + ".narration")
                        for field in ("voiceId", "model", "file", "path", "src", "audio", "cast"):
                            if _present(x.get(field)):
                                found.append(f"{p}.{field}")
                    else:
                        found.append(p)
                if nk in {"type", "kind", "role", "tracktype", "layertype", "category", "streamtype"} and isinstance(x, str):
                    if _key(x) in AUDIO_ROLES:
                        # Nomes visuais como impact/hit só contam quando há indício de áudio.
                        audio_context = any(w in path.lower() for w in ("audio", "sound", "music", "trilha", "layers", "tracks", "stem", "mix"))
                        has_file = any(_is_audio_file(x2) for x2 in v.values() if isinstance(x2, str))
                        explicit = _key(x) not in {"impact", "hit", "boom", "fx"}
                        if (audio_context or has_file or explicit) and v.get("enabled") is not False:
                            found.append(f"{p} = {x}")
                walk(x, p, nk)
        elif isinstance(v, list):
            for i, x in enumerate(v):
                walk(x, f"{path}[{i}]", parent)
        elif isinstance(v, str):
            if _is_audio_file(v) and _sfx_path(v):
                found.append(f"{path} = {v}")

    walk(obj, where)
    return list(dict.fromkeys(found))


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def event_time(e):
    if _num(e):
        return float(e)
    if isinstance(e, dict):
        for k in ("t", "time", "start", "startS", "at"):
            if k in e:
                return float(e[k]) if _num(e[k]) else None
    return None


def effect_type(e):
    if not isinstance(e, dict):
        return ""
    t = str(e.get("type") or e.get("kind") or "").strip().lower().replace("_", "-")
    aliases = {"speedramp": "speed-ramp", "velocity": "speed-ramp", "tremor": "shake", "punchin": "punch-in"}
    return aliases.get(t, t)


def resolve_json(value, folder, label, errors):
    if isinstance(value, (dict, list)):
        return value
    if isinstance(value, str) and value.strip():
        p = Path(value)
        if not p.is_absolute():
            p = Path(folder) / p
        try:
            with open(p, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError) as exc:
            errors.append(f"{label}: arquivo JSON ausente ou inválido ({value}): {exc}")
            return None
    return None


def check_beats(beat_map, timeline, extra=None):
    errs = []
    if not isinstance(beat_map, dict):
        return ["Aura Drop exige beatMap (mapa de batidas gerado da música)"]
    beats = beat_map.get("beats")
    fps = beat_map.get("fps", 30)
    if not _num(fps) or not 10 <= fps <= 120:
        return [f"beatMap.fps inválido: {fps}"]
    if not isinstance(beats, list) or len(beats) < 2 or not all(_num(b) and b >= 0 for b in beats):
        return ["beatMap.beats precisa listar as batidas detectadas na música"]
    if any(b <= a for a, b in zip(beats, beats[1:])):
        return ["beatMap.beats precisa estar em ordem crescente, sem repetições"]
    duration = beat_map.get("duration")
    if not _num(duration) or duration <= 0:
        return ["beatMap.duration inválido ou ausente"]
    tol = 1.0 / fps + 1e-6

    def aligned(t):
        # Busca por proximidade; o número de batidas é pequeno.
        return min(abs(t - b) for b in beats) <= tol

    def check(t, label):
        if t is None:
            errs.append(f"{label}: tempo inválido")
        elif t < 0 or t > duration + tol:
            errs.append(f"{label}: {t:.3f} s fora da duração do vídeo")
        elif not aligned(t):
            nearest = min(beats, key=lambda b: abs(t - b))
            errs.append(f"{label} em {t:.3f} s fora da batida (mais próxima: {nearest:.3f} s; tolerância ±1 frame)")

    drop = beat_map.get("dropTime")
    check(float(drop) if _num(drop) else None, "beatMap.dropTime")

    sources = []
    if isinstance(timeline, dict):
        sources.append(("timeline", timeline))
    for label, obj in (extra or []):
        if isinstance(obj, dict):
            sources.append((label, obj))

    all_cuts = []
    for label, obj in sources:
        cuts = obj.get("cuts")
        local = []
        if cuts is not None:
            if not isinstance(cuts, list):
                errs.append(f"{label}.cuts precisa ser uma lista")
                cuts = []
            previous = None
            for i, c in enumerate(cuts):
                t = event_time(c)
                if t is None:
                    errs.append(f"{label}.cuts[{i}]: tempo inválido")
                    continue
                if previous is not None and t <= previous:
                    errs.append(f"{label}.cuts precisa estar em ordem crescente, sem repetições")
                previous = t
                if i == 0 and abs(t) < 1e-9:
                    continue  # início do vídeo não é um corte entre cenas
                local.append(t)
                check(t, f"{label}.cuts[{i}]")
        shots = obj.get("shots")
        if isinstance(shots, list):
            for i, sh in enumerate(shots):
                if not isinstance(sh, dict):
                    errs.append(f"{label}.shots[{i}] inválido")
                    continue
                if i > 0:
                    t = event_time(sh)
                    if t is None:
                        errs.append(f"{label}.shots[{i}]: tempo inválido")
                    else:
                        local.append(t)
                        check(t, f"{label}.shots[{i}]")
                for e in sh.get("effects") or []:
                    _check_effect(e, f"{label}.shots[{i}].effects", errs, check)
        effects = obj.get("effects")
        if effects is not None:
            if isinstance(effects, dict):
                # Formato agrupado: {"flash": [1.0, ...], "zoom": [...]}
                flat = []
                for typ, items in effects.items():
                    if not isinstance(items, list):
                        errs.append(f"{label}.effects.{typ} precisa ser uma lista")
                        continue
                    for it in items:
                        flat.append(dict(it, type=it.get("type", typ)) if isinstance(it, dict) else {"type": typ, "t": it})
                effects = flat
            if not isinstance(effects, list):
                errs.append(f"{label}.effects precisa ser uma lista")
            else:
                for i, e in enumerate(effects):
                    _check_effect(e, f"{label}.effects[{i}]", errs, check)
        all_cuts.extend(local)

    if not all_cuts:
        errs.append("Aura Drop exige os cortes em auraTimeline.cuts")
    elif _num(drop) and not any(abs(c - drop) <= 2 * tol for c in all_cuts):
        errs.append(f"falta corte no drop ({drop:.3f} s)")
    return list(dict.fromkeys(errs))


def _check_effect(e, label, errs, check):
    t = event_time(e)
    check(t, label)
    if isinstance(e, dict):
        end = e.get("end")
        if end is not None and effect_type(e) == "speed-ramp":
            check(float(end) if _num(end) else None, label + ".end")


def check_deliverable(folder, d=None):
    folder = Path(folder)
    errs = []
    if d is None:
        try:
            d = json.loads((folder / "deliverable.json").read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            return [f"deliverable.json ausente ou inválido: {exc}"]
    if not applies(d, folder):
        return errs

    track = find_track(audio_url=d.get("audioUrl"))
    if not track:
        errs.append("Aura Drop exige um phonk famoso de config/aura_phonk_tracks.json (audioUrl fora da lista)")
    audio = d.get("audio")
    if not isinstance(audio, dict):
        errs.append('Aura Drop exige audio.mode = "music-only"')
    else:
        if audio.get("mode") != "music-only":
            errs.append('Aura Drop exige audio.mode = "music-only"')
        if audio.get("trackId"):
            chosen = find_track(track_id=audio["trackId"])
            if not chosen or (track and chosen["id"] != track["id"]):
                errs.append("audio.trackId não corresponde ao phonk de config/aura_phonk_tracks.json")
        layers = audio.get("layers")
        if not isinstance(layers, list) or len(layers) != 1 or not isinstance(layers[0], dict) or str(layers[0].get("type", "")).lower() != "music":
            errs.append("audio.layers precisa conter uma única camada, do tipo music")
        processing = audio.get("processing", [])
        if not isinstance(processing, list) or any(str(p) not in {"normalization", "fade-in", "fade-out"} for p in processing):
            errs.append("audio.processing só permite normalization, fade-in e fade-out")
    voice = d.get("voice")
    if not isinstance(voice, dict) or voice.get("narration") is not False:
        errs.append("Aura Drop exige voice.narration = false")

    found = scan_audio_metadata(d)
    extras = []
    sidecars = {}
    for name in ("timeline.json", "aura-timeline.json", "sfx-plan.json", "audio/out/plan.json",
                 "audio/sfx_timeline.json", "card.json", "reference-blueprint.json"):
        p = folder / name
        if p.is_file():
            sidecars[name] = p
    for k in ("timeline", "auraTimeline", "beatMap"):
        if isinstance(d.get(k), str):
            sidecars[k] = folder / d[k]

    loaded = {}
    for name, p in sidecars.items():
        try:
            loaded[name] = json.loads(Path(p).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            errs.append(f"{name}: JSON inválido ({exc})")
            continue
        if name == "reference-blueprint.json":
            continue
        if name == "sfx-plan.json":
            found.append(f"{name} presente na pasta")
        found.extend(scan_audio_metadata(loaded[name], name))

    if folder.is_dir():
        music = None
        if isinstance(audio, dict) and isinstance(audio.get("layers"), list) and audio["layers"] and isinstance(audio["layers"][0], dict):
            music = audio["layers"][0].get("file")
        music_path = (folder / music).resolve() if isinstance(music, str) and music else None
        for root, dirs, files in os.walk(folder):
            dirs[:] = [x for x in dirs if x not in {".git", "node_modules", "__pycache__"}]
            for fn in files:
                p = Path(root) / fn
                if p.suffix.lower() not in AUDIO_EXT:
                    continue
                rel = p.relative_to(folder).as_posix()
                if _sfx_path(rel) and (music_path is None or p.resolve() != music_path):
                    found.append(f"arquivo {rel}")

    for f in dict.fromkeys(found):
        errs.append(f"Aura Drop é somente música: efeito sonoro ou voz proibido ({f})")

    beat_map = resolve_json(d.get("beatMap"), folder, "beatMap", errs)
    timeline_key = "auraTimeline" if d.get("auraTimeline") is not None else "timeline"
    timeline = resolve_json(d.get(timeline_key), folder, timeline_key, errs)
    for k in ("timeline", "auraTimeline", "cuts", "effects"):
        if k == timeline_key or d.get(k) is None:
            continue
        if k in ("cuts", "effects"):
            extras.append(("deliverable", {k: d[k]}))
        else:
            obj = resolve_json(d[k], folder, k, errs)
            if obj is not None:
                extras.append((k, obj))
    for name in ("timeline.json", "aura-timeline.json"):
        if name in loaded and isinstance(loaded[name], dict):
            extras.append((name, loaded[name]))
    errs.extend(check_beats(beat_map, timeline, extras))

    if isinstance(beat_map, dict) and _num(beat_map.get("dropTime")) and _num(beat_map.get("duration")) and beat_map["duration"] > 0:
        pct = d.get("productRevealPct")
        if _num(pct):
            fp = beat_map.get("fps", 30)
            tolerance = (2.0 / fp + 0.002) if _num(fp) and fp > 0 else 0.07
            if abs(pct * beat_map["duration"] - beat_map["dropTime"]) > tolerance:
                errs.append("productRevealPct não corresponde ao drop em beatMap.dropTime")

    overlay = d.get("auraOverlay")
    if not isinstance(overlay, dict):
        errs.append("Aura Drop exige auraOverlay com um único texto fixo centralizado")
    else:
        errs.extend(text_errors(overlay.get("centeredText")))
        if str(overlay.get("textColor", "")).lower() not in {"#ffffff", "#fff", "white"}:
            errs.append("auraOverlay.textColor precisa ser branco")
        if str(overlay.get("strokeColor", "")).lower() not in {"#000000", "#000", "black"}:
            errs.append("auraOverlay.strokeColor precisa ser preto")
        if overlay.get("fixedCenter") is not True or overlay.get("singleOverlay") is not True:
            errs.append("auraOverlay precisa ser um único texto fixo no centro")
        if not re.search(r"tiktok\s*sans", str(overlay.get("fontFamily", "")), re.I):
            errs.append("auraOverlay.fontFamily precisa ser TikTok Sans Bold")

    # Se houver mais de uma faixa de áudio no vídeo, a segunda só pode ser uma mistura extra.
    import shutil
    import subprocess
    if shutil.which("ffprobe"):
        for name in ("video.mp4", "video-web.mp4"):
            p = folder / name
            if not p.is_file():
                continue
            try:
                out = subprocess.run(
                    ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,r_frame_rate:format=duration", "-of", "json", str(p)],
                    capture_output=True, text=True, check=True, timeout=30,
                )
                info = json.loads(out.stdout)
            except (OSError, ValueError, subprocess.SubprocessError):
                errs.append(f"{name}: não foi possível ler o arquivo com ffprobe")
                continue
            streams = info.get("streams") or []
            aud = [s for s in streams if s.get("codec_type") == "audio"]
            if len(aud) != 1:
                errs.append(f"{name}: Aura Drop exige exatamente uma faixa de áudio (tem {len(aud)})")
            if isinstance(beat_map, dict):
                try:
                    actual = float((info.get("format") or {}).get("duration"))
                except (TypeError, ValueError):
                    actual = None
                fp = beat_map.get("fps", 30)
                if actual is not None and _num(beat_map.get("duration")) and abs(actual - beat_map["duration"]) > 0.2:
                    errs.append(f"{name}: duração {actual:.2f} s difere do beatMap ({beat_map['duration']:.2f} s)")
                for s in streams:
                    if s.get("codec_type") == "video" and _num(fp):
                        try:
                            a, b = str(s.get("r_frame_rate", "0/1")).split("/")
                            real = float(a) / float(b)
                        except (ValueError, ZeroDivisionError):
                            real = 0
                        if real and abs(real - fp) > 0.1:
                            errs.append(f"{name}: fps {real:g} difere do beatMap.fps {fp:g}")
    return list(dict.fromkeys(errs))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("uso: python -m tsf.aura_rules <pasta>", file=sys.stderr)
        sys.exit(2)
    result = check_deliverable(sys.argv[1])
    for msg in result:
        print("FALHA " + msg)
    if not result:
        print("ok    Aura Drop somente música, cortes e efeitos na batida e texto adaptado")
    sys.exit(1 if result else 0)
