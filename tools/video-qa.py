#!/usr/bin/env python3
"""Portão objetivo e bloqueante de QA técnico/visual de vídeo TikTok Shop (desde 26/12/2026).

Uso:
  python3 tools/video-qa.py <pasta-da-entrega | video.mp4 ...> [--cover cover.jpg] [--max-mb 8] [--out qa/video/report.json]

Se receber uma pasta, analisa `video.mp4` (se existir) e `video-web.mp4` (limite padrão 8 MB)
e a `cover.jpg` da pasta (se existir e --cover não for passado).

Reprova (exit 1) quando:
  - resolução diferente de 1080x1920, FPS diferente de ~30 ou vídeo VFR;
  - duração fora de 25–90 s;
  - dessincronia áudio/vídeo > 0,35 s (ou áudio ausente);
  - video-web.mp4 acima de 8 MB (ou acima de --max-mb);
  - qualquer erro de decodificação do ffmpeg;
  - frames pretos/quase pretos (média < 12 e desvio < 10) ou tela chapada/vazia (desvio < 8)
    por mais de 0,5 s seguidos (análise a 2 fps, 180x320);
  - trecho congelado/sem animação (diferença média absoluta < 0,8) por mais de 2,5 s seguidos;
  - capa (--cover): diferente de 1080x1920, > 300 KB, corrompida ou escura/vazia (média < 18 ou desvio < 15).

Grava um relatório JSON estruturado (padrão: qa/video/report.json) e sai 0 só com 0 falhas.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from fractions import Fraction

import numpy as np

WIDTH, HEIGHT = 1080, 1920
FPS_TARGET = 30.0
FPS_TOL = 0.05
MIN_DUR, MAX_DUR = 25.0, 90.0
MAX_AV_DESYNC = 0.35
WEB_MAX_MB = 8.0
SAMPLE_FPS = 2.0
LOW_W, LOW_H = 180, 320
BLACK_MEAN, BLACK_STD = 12.0, 10.0
FLAT_STD = 8.0
EMPTY_MAX_RUN = 0.5
FREEZE_DIFF = 0.8
FREEZE_MAX_RUN = 2.5
COVER_MAX_BYTES = 300 * 1024
COVER_MIN_MEAN, COVER_MIN_STD = 18.0, 15.0


def ts(t):
    t = max(0.0, float(t))
    return "%02d:%05.2f" % (int(t // 60), t % 60)


def frac(s):
    try:
        f = Fraction(str(s))
        return float(f) if f.denominator else None
    except Exception:
        return None


def ffprobe_json(path):
    proc = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
        capture_output=True, text=True,
    )
    try:
        data = json.loads(proc.stdout or "{}")
    except json.JSONDecodeError:
        data = {}
    return data, (proc.stderr or "").strip(), proc.returncode


def runs(mask):
    """Devolve [(inicio, fim_exclusivo)] de sequências True em mask."""
    out, start = [], None
    for i, v in enumerate(mask):
        if v and start is None:
            start = i
        elif not v and start is not None:
            out.append((start, i))
            start = None
    if start is not None:
        out.append((start, len(mask)))
    return out


def decode_lowres(path):
    """Decodifica o vídeo inteiro (vídeo + áudio) e devolve frames em cinza 180x320 a 2 fps + erros."""
    cmd = [
        "ffmpeg", "-v", "error", "-nostdin", "-i", path,
        "-map", "0:v:0",
        "-vf", "fps=%g,scale=%d:%d:flags=area,format=gray" % (SAMPLE_FPS, LOW_W, LOW_H),
        "-f", "rawvideo", "-",
    ]
    proc = subprocess.run(cmd, capture_output=True)
    err = proc.stderr.decode("utf8", "replace").strip()
    raw = proc.stdout
    n = len(raw) // (LOW_W * LOW_H)
    frames = np.frombuffer(raw[: n * LOW_W * LOW_H], dtype=np.uint8).reshape(n, LOW_H, LOW_W).astype(np.float32)
    audio_err = ""
    data, _, _ = ffprobe_json(path)
    if any(s.get("codec_type") == "audio" for s in data.get("streams", [])):
        ap = subprocess.run(
            ["ffmpeg", "-v", "error", "-nostdin", "-i", path, "-map", "0:a:0", "-f", "null", "-"],
            capture_output=True,
        )
        audio_err = ap.stderr.decode("utf8", "replace").strip()
        if ap.returncode:
            audio_err = audio_err or "ffmpeg saiu com código %d ao decodificar o áudio" % ap.returncode
    if proc.returncode:
        err = err or "ffmpeg saiu com código %d ao decodificar o vídeo" % proc.returncode
    return frames, err, audio_err


def check_video(path, max_mb=None):
    t0 = time.time()
    res = {"arquivo": path, "tipo": "video", "falhas": [], "avisos": [], "metricas": {}}
    fail = res["falhas"].append
    m = res["metricas"]
    if not os.path.isfile(path):
        fail("arquivo não encontrado: %s" % path)
        return res
    size = os.path.getsize(path)
    m["bytes"] = size
    m["mb"] = round(size / (1024 * 1024), 3)

    data, perr, code = ffprobe_json(path)
    streams = data.get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video"), None)
    a = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if v is None:
        fail("sem stream de vídeo legível%s" % (": " + perr if perr else ""))
        res["segundos"] = round(time.time() - t0, 2)
        return res
    if perr:
        fail("ffprobe reportou erro: %s" % perr.splitlines()[0])

    w, h = int(v.get("width") or 0), int(v.get("height") or 0)
    rot = 0
    for sd in v.get("side_data_list", []) or []:
        if "rotation" in sd:
            try:
                rot = int(float(sd["rotation"]))
            except Exception:
                pass
    if abs(rot) % 180 == 90:
        w, h = h, w
    m["resolucao"] = "%dx%d" % (w, h)
    if (w, h) != (WIDTH, HEIGHT):
        fail("resolução %dx%d, esperado exatamente 1080x1920" % (w, h))

    r_fps = frac(v.get("r_frame_rate"))
    a_fps = frac(v.get("avg_frame_rate"))
    m["r_frame_rate"] = v.get("r_frame_rate")
    m["avg_frame_rate"] = v.get("avg_frame_rate")
    m["fps"] = round(a_fps, 3) if a_fps else None
    if not a_fps or abs(a_fps - FPS_TARGET) > FPS_TOL:
        fail("FPS %.3f, esperado 30 constante" % (a_fps or 0.0))
    if r_fps and a_fps and abs(r_fps - a_fps) > 0.01:
        fail("vídeo com FPS variável (VFR): r_frame_rate=%s, avg_frame_rate=%s" % (v.get("r_frame_rate"), v.get("avg_frame_rate")))

    def fnum(x):
        try:
            return float(x)
        except Exception:
            return None

    vdur = fnum(v.get("duration"))
    adur = fnum(a.get("duration")) if a else None
    fdur = fnum((data.get("format") or {}).get("duration"))
    dur = vdur or fdur
    m["duracao_s"] = round(dur, 3) if dur else None
    if not dur or dur < MIN_DUR or dur > MAX_DUR:
        fail("duração %s s fora da faixa 25–90 s" % ("%.2f" % dur if dur else "?"))

    if a is None:
        fail("sem stream de áudio (narração/SFX ausentes)")
    else:
        vstart = fnum(v.get("start_time")) or 0.0
        astart = fnum(a.get("start_time")) or 0.0
        diffs = [abs(astart - vstart)]
        if vdur and adur:
            diffs.append(abs((astart + adur) - (vstart + vdur)))
            diffs.append(abs(adur - vdur))
        desync = max(diffs)
        m["dessincronia_av_s"] = round(desync, 3)
        if desync > MAX_AV_DESYNC:
            fail("dessincronia áudio/vídeo de %.3f s (máximo %.2f s)" % (desync, MAX_AV_DESYNC))

    if max_mb is not None:
        m["limite_mb"] = max_mb
        if size > max_mb * 1024 * 1024:
            fail("arquivo com %.2f MB acima do limite de %g MB" % (size / (1024 * 1024), max_mb))

    frames, verr, aerr = decode_lowres(path)
    if verr:
        fail("erro de decodificação ffmpeg (vídeo): %s" % verr.splitlines()[0])
    if aerr:
        fail("erro de decodificação ffmpeg (áudio): %s" % aerr.splitlines()[0])
    n = len(frames)
    m["frames_analisados"] = n
    m["amostragem_fps"] = SAMPLE_FPS
    if n == 0:
        fail("nenhum frame decodificado")
        res["segundos"] = round(time.time() - t0, 2)
        return res

    step = 1.0 / SAMPLE_FPS
    means = frames.mean(axis=(1, 2))
    stds = frames.std(axis=(1, 2))
    black = (means < BLACK_MEAN) & (stds < BLACK_STD)
    flat = (stds < FLAT_STD) & ~black
    m["menor_media_luminancia"] = round(float(means.min()), 2)
    m["menor_desvio"] = round(float(stds.min()), 2)
    res["trechos_pretos"] = []
    res["trechos_chapados"] = []
    for label, mask, bucket in (("preto/quase preto", black, "trechos_pretos"), ("chapado/vazio", flat, "trechos_chapados")):
        for i, j in runs(mask):
            length = (j - i) * step
            item = {"inicio_s": round(i * step, 2), "fim_s": round(j * step, 2), "duracao_s": round(length, 2)}
            res[bucket].append(item)
            if length > EMPTY_MAX_RUN + 1e-6:
                fail("frame %s de %s a %s (%.2f s seguidos, máximo %.1f s)" % (label, ts(i * step), ts(j * step), length, EMPTY_MAX_RUN))

    res["trechos_congelados"] = []
    if n >= 2:
        diffs = np.abs(np.diff(frames, axis=0)).mean(axis=(1, 2))
        m["menor_diferenca_entre_frames"] = round(float(diffs.min()), 3)
        m["diferenca_media_entre_frames"] = round(float(diffs.mean()), 3)
        frozen = diffs < FREEZE_DIFF
        for i, j in runs(frozen):
            # diff k compara o frame k com k+1: o trecho parado vai de i*step até (j+1)*step
            start, end = i * step, (j + 1) * step
            length = end - start
            res["trechos_congelados"].append({"inicio_s": round(start, 2), "fim_s": round(end, 2), "duracao_s": round(length, 2)})
            if length > FREEZE_MAX_RUN + 1e-6:
                fail("trecho congelado/sem animação de %s a %s (%.2f s seguidos, máximo %.1f s)" % (ts(start), ts(end), length, FREEZE_MAX_RUN))

    res["segundos"] = round(time.time() - t0, 2)
    return res


def check_cover(path):
    t0 = time.time()
    res = {"arquivo": path, "tipo": "capa", "falhas": [], "avisos": [], "metricas": {}}
    fail = res["falhas"].append
    m = res["metricas"]
    if not os.path.isfile(path):
        fail("capa não encontrada: %s" % path)
        return res
    size = os.path.getsize(path)
    m["bytes"] = size
    if size > COVER_MAX_BYTES:
        fail("capa com %.1f KB, acima de 300 KB" % (size / 1024))
    try:
        from PIL import Image
        with Image.open(path) as im:
            im.load()
            fmt = im.format
            w, h = im.size
            g = np.asarray(im.convert("L"), dtype=np.float32)
    except Exception as e:  # noqa: BLE001
        fail("capa corrompida ou ilegível: %s" % e)
        res["segundos"] = round(time.time() - t0, 2)
        return res
    m["formato"] = fmt
    m["resolucao"] = "%dx%d" % (w, h)
    if (w, h) != (WIDTH, HEIGHT):
        fail("capa %dx%d, esperado 1080x1920" % (w, h))
    mean, std = float(g.mean()), float(g.std())
    m["media_luminancia"] = round(mean, 2)
    m["desvio"] = round(std, 2)
    if mean < COVER_MIN_MEAN or std < COVER_MIN_STD:
        fail("capa escura/vazia (média %.1f, desvio %.1f; mínimo média %.0f e desvio %.0f)" % (mean, std, COVER_MIN_MEAN, COVER_MIN_STD))
    res["segundos"] = round(time.time() - t0, 2)
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description="Portão bloqueante de QA técnico e visual (TikTok Shop).")
    ap.add_argument("alvos", nargs="+", help="pasta da entrega ou arquivos de vídeo")
    ap.add_argument("--cover", help="capa dedicada cover.jpg")
    ap.add_argument("--max-mb", type=float, default=None, help="limite de tamanho em MB (use 8 para video-web.mp4)")
    ap.add_argument("--out", default=os.path.join("qa", "video", "report.json"), help="relatório JSON")
    args = ap.parse_args(argv)

    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        print("FALHA ffmpeg/ffprobe não encontrados no PATH")
        return 2

    videos, covers = [], []
    for alvo in args.alvos:
        if os.path.isdir(alvo):
            master = os.path.join(alvo, "video.mp4")
            web = os.path.join(alvo, "video-web.mp4")
            if os.path.isfile(master):
                videos.append((master, args.max_mb))
            if os.path.isfile(web):
                videos.append((web, args.max_mb if args.max_mb is not None else WEB_MAX_MB))
            if not os.path.isfile(master) and not os.path.isfile(web):
                videos.append((web, args.max_mb))
            cov = os.path.join(alvo, "cover.jpg")
            if not args.cover and os.path.isfile(cov):
                covers.append(cov)
        else:
            mb = args.max_mb
            if mb is None and os.path.basename(alvo) == "video-web.mp4":
                mb = WEB_MAX_MB
            videos.append((alvo, mb))
    if args.cover:
        covers.append(args.cover)

    results = []
    for path, mb in videos:
        results.append(check_video(path, mb))
    for c in covers:
        results.append(check_cover(c))

    import sys as _sys
    _root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if _root not in _sys.path:
        _sys.path.insert(0, _root)
    from tsf import aura_rules as _aura
    _seen = set()
    for _alvo in args.alvos:
        _folder = os.path.abspath(_alvo if os.path.isdir(_alvo) else os.path.dirname(os.path.abspath(_alvo)))
        if _folder in _seen or not os.path.isfile(os.path.join(_folder, "deliverable.json")):
            continue
        _seen.add(_folder)
        with open(os.path.join(_folder, "deliverable.json"), encoding="utf-8") as _fh:
            _d = json.load(_fh)
        if _aura.applies(_d, _folder):
            results.append(dict(arquivo=os.path.join(_folder, "deliverable.json"), tipo="aura-drop",
                                falhas=_aura.check_deliverable(_folder, _d), metricas={}))

    total = 0
    for r in results:
        nome = r["arquivo"]
        if r["falhas"]:
            for f in r["falhas"]:
                print("FALHA %s: %s" % (nome, f))
        else:
            mt = r["metricas"]
            if r["tipo"] == "aura-drop":
                print("ok    %s: Aura Drop somente música e sincronizado à batida" % nome)
            elif r["tipo"] == "video":
                print("ok    %s: %s, %s fps, %s s, %.2f MB, 0 falhas (%.2f s de análise)" % (
                    nome, mt.get("resolucao"), mt.get("fps"), mt.get("duracao_s"), mt.get("mb", 0), r.get("segundos", 0)))
            else:
                print("ok    %s: capa %s, %.1f KB, 0 falhas" % (nome, mt.get("resolucao"), mt.get("bytes", 0) / 1024))
        total += len(r["falhas"])

    report = {
        "ferramenta": "tools/video-qa.py",
        "geradoEm": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "criterios": {
            "resolucao": "1080x1920", "fps": "30 constante (sem VFR)", "duracao_s": [MIN_DUR, MAX_DUR],
            "dessincronia_av_max_s": MAX_AV_DESYNC, "video_web_max_mb": WEB_MAX_MB,
            "preto": {"media_menor_que": BLACK_MEAN, "desvio_menor_que": BLACK_STD, "max_s": EMPTY_MAX_RUN},
            "chapado": {"desvio_menor_que": FLAT_STD, "max_s": EMPTY_MAX_RUN},
            "congelado": {"diferenca_menor_que": FREEZE_DIFF, "max_s": FREEZE_MAX_RUN},
            "capa": {"resolucao": "1080x1920", "max_kb": 300, "media_min": COVER_MIN_MEAN, "desvio_min": COVER_MIN_STD},
        },
        "totalFalhas": total,
        "passou": total == 0,
        "resultados": results,
    }
    out = args.out
    if os.path.dirname(out):
        os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    print(("PASSOU: 0 falhas" if total == 0 else "REPROVADO: %d falha(s)" % total) + " — relatório em " + out)
    return 0 if total == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
