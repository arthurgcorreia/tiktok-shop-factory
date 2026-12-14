#!/usr/bin/env python3
"""motion-scan.py — detecta no VÍDEO RENDERIZADO todo evento visual de movimento/aparição (a prova independente do SFX v3).

  audio-venv/bin/python tools/motion-scan.py <video.mp4> --out motion-events.json [--strong 0.4]

Mede por quadro (144x256, fluxo óptico Farneback): divergência radial (>0 = zoom in / algo cresce, <0 = zoom out / encolhe), translação,
diferença de quadro e distância de histograma (corte). Eventos emitidos (t = quadro em que o movimento COMEÇA):
  cut         troca de cena (histograma Bhattacharyya > 0,20)        -> SFX "transition"
  zoom_in     corrida de divergência > +0,12 por >= 6 quadros, pico >= --strong
  zoom_out    idem para divergência < -0,12                          (movimento de câmera/objeto: o grow/shrink de um objeto aparece aqui também)
  camera_move translação forte sem zoom (pan / slide)
  appear      salto de diferença de quadro com câmera parada (objeto/legenda/ícone aparece, pop-up)
Usado por sfx-place.py (--motion-events: vira visualEvents) e por audio-qa.py (cada evento precisa de efeito, senão FALHA).
Calibrado na referência @curiio.lab (5,5 M views): 10 cortes + 33 zooms fortes em 67 s.
"""
import argparse, json, sys
import numpy as np

def scan(path, strong=0.4):
    import cv2
    from scipy.ndimage import uniform_filter1d, median_filter
    cap = cv2.VideoCapture(path); fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    W, H = 144, 256; yy, xx = np.mgrid[0:H, 0:W]; rx = (xx - W / 2) / (W / 2); ry = (yy - H / 2) / (H / 2); rr = np.sqrt(rx ** 2 + ry ** 2) + 1e-6
    prev = ph = None; rows = []
    while True:
        ok, f = cap.read()
        if not ok: break
        small = cv2.resize(f, (W, H), interpolation=cv2.INTER_AREA); g = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        hist = cv2.calcHist([small], [0, 1, 2], None, [8, 8, 8], [0, 256] * 3); hist = cv2.normalize(hist, hist).flatten()
        if prev is not None:
            fl = cv2.calcOpticalFlowFarneback(prev, g, None, 0.5, 3, 15, 3, 5, 1.2, 0); u, v = fl[..., 0], fl[..., 1]
            rows.append((float(np.mean((u * rx + v * ry) / rr)), float(np.mean(np.hypot(u, v))), float(np.mean(u)), float(np.mean(v)),
                         float(np.mean(np.abs(g.astype(float) - prev.astype(float)))), float(cv2.compareHist(ph, hist, cv2.HISTCMP_BHATTACHARYYA))))
        prev, ph = g, hist
    if not rows: return dict(fps=fps, duration=0, events=[])
    a = np.array(rows); n = len(a); t = (np.arange(n) + 1) / fps
    div, mag, tx, ty, diff, hd = a.T
    cuts = [i for i in range(1, n - 1) if hd[i] > 0.2 and hd[i] >= hd[i - 1] and hd[i] >= hd[i + 1]]
    near_cut = np.zeros(n, bool)
    for i in cuts: near_cut[max(0, i - 4): i + 5] = True
    dv = np.where(near_cut, 0, div); ds = uniform_filter1d(dv, 5)
    def runs(mask, vals, minlen=6):
        out = []; i = 0
        while i < n:
            if mask[i]:
                j = i
                while j < n and mask[j]: j += 1
                if j - i >= minlen: out.append((i, j, float(np.abs(vals[i:j]).max())))
                i = j
            else: i += 1
        return out
    ev = [dict(t=round(float(t[i]), 3), type="cut", strength=round(float(hd[i]), 3), dur=0.0) for i in cuts]
    for i, j, pk in runs(ds > 0.12, ds):
        if pk >= strong: ev.append(dict(t=round(float(t[i]), 3), type="zoom_in", strength=round(pk, 3), dur=round(float(t[j - 1] - t[i]), 3)))
    for i, j, pk in runs(ds < -0.12, ds):
        if pk >= strong: ev.append(dict(t=round(float(t[i]), 3), type="zoom_out", strength=round(pk, 3), dur=round(float(t[j - 1] - t[i]), 3)))
    tm = uniform_filter1d(np.hypot(tx, ty), 5); tm = np.where(near_cut, 0, tm)
    zt = [e["t"] for e in ev if e["type"] in ("zoom_in", "zoom_out")]
    for i, j, pk in runs(tm > 0.8, tm):
        if pk >= 2.0 and all(abs(float(t[i]) - z) > 0.3 for z in zt): ev.append(dict(t=round(float(t[i]), 3), type="camera_move", strength=round(pk, 3), dur=round(float(t[j - 1] - t[i]), 3)))
    base = median_filter(diff, size=31, mode="nearest")
    for i in range(1, n - 1):
        if diff[i] > max(2.0 * base[i], 2.5) and diff[i] >= diff[i - 1] and diff[i] >= diff[i + 1] and mag[i] < 0.6 and not near_cut[i]:
            if not any(e["type"] == "appear" and abs(e["t"] - float(t[i])) < 0.15 for e in ev): ev.append(dict(t=round(float(t[i]), 3), type="appear", strength=round(float(diff[i]), 3), dur=0.0))
    ev.sort(key=lambda e: e["t"])
    return dict(fps=fps, duration=round(n / fps + 1 / fps, 3), frames=n + 1, events=ev, params=dict(strong=strong))

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("--out", required=True); ap.add_argument("--strong", type=float, default=0.4)
    a = ap.parse_args(); r = scan(a.video, a.strong); json.dump(r, open(a.out, "w"), indent=1)
    from collections import Counter
    print(json.dumps(dict(events=len(r["events"]), byType=dict(Counter(e["type"] for e in r["events"])), duration=r["duration"])))
