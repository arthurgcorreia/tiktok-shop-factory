#!/usr/bin/env python3
"""Valida o mapa obrigatório de elementos 2D (element-map.json), animação 100% e SFX por animação.

Regra (desde 29/12/2026, pedido do Arthur):
- Todo vídeo 2D precisa de contracts/element-map.json antes do render e na validação final.
- 100% dos elementos em tela precisam estar mapeados e animados (entrada + movimento contínuo/idle; zero estáticos).
- Personagem falante precisa declarar lipSync, blink, headMotion, bodyMotion, gestures e idle.
- Todo evento de entrada/movimento/ênfase/saída precisa de SFX sincronizado (tolerância <= 0,15 s),
  exceto no formato drop-aura (somente música).

Uso:
  python3 tools/validate-element-map.py <element-map.json> [--project <hf_dir>] [--sfx-timeline <json>]
  python3 tools/validate-element-map.py --scaffold <hf_dir> --out <element-map.json>
"""
import argparse
import json
import os
import re
import sys

VALID_TYPES = {
    "character", "background", "prop", "product", "text",
    "badge", "icon", "chart", "effect", "arrow",
}
STATIC_WORDS = {"none", "static", "estatico", "estático", "fixed", "fixo", "still", "parado", ""}
CHAR_MOTION_KEYS = ("lipSync", "blink", "headMotion", "bodyMotion", "gestures", "idle")
SFX_TOLERANCE_SEC = 0.15

IGNORED_TAGS = {
    "template", "script", "style", "defs", "clippath", "lineargradient",
    "radialgradient", "filter", "mask", "pattern", "marker", "symbol", "metadata",
}


def _extract_html_elements(html_text):
    """Retorna ids de elementos visíveis de cena e o texto dos scripts para conferir animação."""
    scripts = "\n".join(re.findall(r"<script[^>]*>(.*?)</script>", html_text, flags=re.S | re.I))
    body = re.sub(r"<(script|style|defs)\b[^>]*>.*?</\1>", "", html_text, flags=re.S | re.I)
    ids = set()
    clips = set()
    for m in re.finditer(r"<([a-zA-Z][\w:-]*)\b([^>]*)>", body):
        tag = m.group(1).lower()
        attrs = m.group(2)
        if tag in IGNORED_TAGS:
            continue
        if re.search(r'data-map-ignore\s*=\s*["\']true["\']', attrs, flags=re.I):
            continue
        id_m = re.search(r'\bid\s*=\s*["\']([^"\']+)["\']', attrs)
        if not id_m:
            continue
        el_id = id_m.group(1).strip()
        if el_id in ("root", "scene-root"):
            continue
        ids.add(el_id)
        if re.search(r'\bclass\s*=\s*["\'][^"\']*\bclip\b', attrs):
            clips.add(el_id)
    return ids, clips, scripts


def _is_animated_in_script(el_id, scripts):
    """Verifica se o elemento #el_id é referenciado pelo script de timeline (GSAP/JS)."""
    escaped = re.escape(el_id)
    patterns = [
        r"#" + escaped + r"(?=[\s\"\',.#:\)\]]|$)",
        r"getElementById\(\s*[\"\']" + escaped + r"[\"\']\s*\)",
        r"querySelector(?:All)?\(\s*[\"\'][^\"\']*#" + escaped + r"[^\"\']*[\"\']\s*\)",
    ]
    return any(re.search(p, scripts) for p in patterns)


def _extract_index_audio_cues(hf_dir):
    """Lê tags <audio data-start=...> do index.html do projeto HyperFrames."""
    idx_path = os.path.join(hf_dir, "index.html")
    if not os.path.isfile(idx_path):
        return []
    with open(idx_path, encoding="utf-8") as fh:
        text = fh.read()
    cues = []
    for m in re.finditer(r"<audio\b([^>]*)>", text, flags=re.I):
        attrs = m.group(1)
        src_m = re.search(r'\bsrc\s*=\s*["\']([^"\']+)["\']', attrs)
        st_m = re.search(r'\bdata-start\s*=\s*["\']([^"\']+)["\']', attrs)
        id_m = re.search(r'\bid\s*=\s*["\']([^"\']+)["\']', attrs)
        if st_m:
            try:
                cues.append({
                    "id": id_m.group(1) if id_m else "",
                    "src": src_m.group(1) if src_m else "",
                    "timeSec": float(st_m.group(1)),
                })
            except ValueError:
                pass
    return cues


def validate_element_map(data, project_dir=None, sfx_timeline=None):
    errors = []
    warnings = []
    stats = {"scenes": 0, "elements": 0, "talkingCharacters": 0, "sfxCues": 0}

    if not isinstance(data, dict):
        return ["element-map.json inválido: raiz precisa ser objeto JSON"], warnings, stats

    for key in ("version", "slug", "format", "fps", "durationSec", "scenes"):
        if key not in data:
            errors.append(f"campo obrigatório ausente na raiz: {key}")

    if data.get("format") not in (None, "2d-hyperframes"):
        errors.append(f"format inválido: {data.get('format')!r} (esperado '2d-hyperframes')")

    if data.get("fps") not in (None, 30):
        errors.append(f"fps inválido: {data.get('fps')!r} (esperado 30)")

    edit_format = (data.get("editFormat") or "standard").strip().lower()
    music_only = edit_format == "drop-aura"

    scenes = data.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        errors.append("scenes precisa ser lista não vazia")
        return errors, warnings, stats

    stats["scenes"] = len(scenes)
    seen_scenes = set()
    all_mapped_sfx = []

    for sc in scenes:
        if not isinstance(sc, dict):
            errors.append("cena inválida (não é objeto)")
            continue
        sid = str(sc.get("id") or "").strip()
        if not sid:
            errors.append("cena sem id")
            continue
        if sid in seen_scenes:
            errors.append(f"cena duplicada: {sid}")
        seen_scenes.add(sid)

        s_start = sc.get("startSec")
        s_end = sc.get("endSec")
        if not isinstance(s_start, (int, float)) or not isinstance(s_end, (int, float)) or s_end <= s_start:
            errors.append(f"cena {sid}: startSec/endSec inválidos ({s_start}..{s_end})")

        elems = sc.get("elements")
        if not isinstance(elems, list) or not elems:
            errors.append(f"cena {sid}: elements precisa ser lista não vazia")
            continue

        seen_el_ids = set()
        for el in elems:
            if not isinstance(el, dict):
                errors.append(f"cena {sid}: elemento inválido")
                continue
            eid = str(el.get("id") or "").strip()
            if not eid:
                errors.append(f"cena {sid}: elemento sem id")
                continue
            if eid in seen_el_ids:
                errors.append(f"cena {sid}: elemento duplicado #{eid}")
            seen_el_ids.add(eid)
            stats["elements"] += 1

            etype = str(el.get("type") or "").strip()
            if etype not in VALID_TYPES:
                errors.append(f"cena {sid} #{eid}: type inválido ({etype!r})")

            if etype == "character" and el.get("talks"):
                stats["talkingCharacters"] += 1
                cm = el.get("characterMotion")
                if not isinstance(cm, dict):
                    errors.append(f"cena {sid} #{eid}: personagem falante exige characterMotion completo ({', '.join(CHAR_MOTION_KEYS)})")
                else:
                    for ck in CHAR_MOTION_KEYS:
                        val = str(cm.get(ck) or "").strip()
                        if val.lower() in STATIC_WORDS or len(val) < 2:
                            errors.append(f"cena {sid} #{eid}: characterMotion.{ck} ausente ou estático")

            anims = el.get("animations")
            if not isinstance(anims, dict):
                errors.append(f"cena {sid} #{eid}: animations ausente")
                continue

            ent = anims.get("entrance")
            ent_t = None
            if not isinstance(ent, dict):
                errors.append(f"cena {sid} #{eid}: animations.entrance obrigatório (zero elementos estáticos)")
            else:
                et = str(ent.get("type") or "").strip().lower()
                if et in STATIC_WORDS:
                    errors.append(f"cena {sid} #{eid}: animations.entrance.type não pode ser estático ({et!r})")
                dur = ent.get("durationSec")
                if not isinstance(dur, (int, float)) or dur <= 0:
                    errors.append(f"cena {sid} #{eid}: animations.entrance.durationSec deve ser > 0")
                if isinstance(ent.get("startSec"), (int, float)):
                    ent_t = float(ent["startSec"])
                else:
                    errors.append(f"cena {sid} #{eid}: animations.entrance.startSec inválido")

            idle = anims.get("idle")
            if not isinstance(idle, dict):
                errors.append(f"cena {sid} #{eid}: animations.idle obrigatório (todo elemento precisa de movimento contínuo)")
            else:
                it = str(idle.get("type") or "").strip().lower()
                if it in STATIC_WORDS:
                    errors.append(f"cena {sid} #{eid}: animations.idle.type não pode ser estático ({it!r})")
                ist = idle.get("startSec")
                ien = idle.get("endSec")
                if not isinstance(ist, (int, float)) or not isinstance(ien, (int, float)) or ien <= ist:
                    errors.append(f"cena {sid} #{eid}: animations.idle startSec/endSec inválidos")

            sfx_list = el.get("sfx")
            if not isinstance(sfx_list, list):
                errors.append(f"cena {sid} #{eid}: sfx precisa ser lista")
                sfx_list = []

            if not music_only:
                if not sfx_list:
                    errors.append(f"cena {sid} #{eid}: elemento animado sem nenhum SFX mapeado")
                else:
                    sfx_times = []
                    for cue in sfx_list:
                        if not isinstance(cue, dict):
                            errors.append(f"cena {sid} #{eid}: cue de SFX inválido")
                            continue
                        ct = cue.get("timeSec")
                        cf = str(cue.get("sfx") or "").strip()
                        if not isinstance(ct, (int, float)) or ct < 0 or not cf:
                            errors.append(f"cena {sid} #{eid}: cue de SFX incompleto ({cue})")
                            continue
                        sfx_times.append(float(ct))
                        all_mapped_sfx.append((sid, eid, float(ct), cf))
                        stats["sfxCues"] += 1

                    if ent_t is not None and sfx_times:
                        if not any(abs(t - ent_t) <= SFX_TOLERANCE_SEC for t in sfx_times):
                            errors.append(
                                f"cena {sid} #{eid}: entrada em {ent_t:.2f}s sem SFX alinhado (tolerância <= {SFX_TOLERANCE_SEC:.2f}s)"
                            )
                    for emp in anims.get("emphasis") or []:
                        if isinstance(emp, dict) and isinstance(emp.get("timeSec"), (int, float)):
                            etm = float(emp["timeSec"])
                            if not any(abs(t - etm) <= SFX_TOLERANCE_SEC for t in sfx_times):
                                errors.append(
                                    f"cena {sid} #{eid}: ênfase em {etm:.2f}s sem SFX alinhado (tolerância <= {SFX_TOLERANCE_SEC:.2f}s)"
                                )

        if project_dir:
            comp_path = os.path.join(project_dir, "compositions", f"{sid}.html")
            if not os.path.isfile(comp_path):
                comp_path = os.path.join(project_dir, "scenes", f"{sid}.html")
            if not os.path.isfile(comp_path):
                errors.append(f"cena {sid}: arquivo HTML não encontrado em {project_dir}")
            else:
                with open(comp_path, encoding="utf-8") as fh:
                    html_text = fh.read()
                html_ids, clip_ids, scripts = _extract_html_elements(html_text)
                unmapped_clips = sorted(clip_ids - seen_el_ids)
                if unmapped_clips:
                    errors.append(f"cena {sid}: elementos .clip no HTML fora do element-map.json: {', '.join(unmapped_clips)}")
                for eid in sorted(seen_el_ids):
                    if eid not in html_ids:
                        errors.append(f"cena {sid}: elemento #{eid} listado no mapa não existe no HTML")
                    elif not _is_animated_in_script(eid, scripts):
                        errors.append(f"cena {sid}: elemento #{eid} está estático (não animado no script da cena)")

    if not music_only and (sfx_timeline is not None or project_dir):
        mix_times = []
        if sfx_timeline is not None:
            raw_list = sfx_timeline.get("cues") if isinstance(sfx_timeline, dict) else sfx_timeline
            for item in raw_list or []:
                if isinstance(item, dict):
                    t = item.get("timeSec", item.get("t", item.get("start")))
                    if isinstance(t, (int, float)):
                        mix_times.append(float(t))
        elif project_dir:
            mix_times = [c["timeSec"] for c in _extract_index_audio_cues(project_dir)]
        if mix_times:
            for sid, eid, ct, cf in all_mapped_sfx:
                if not any(abs(mt - ct) <= SFX_TOLERANCE_SEC for mt in mix_times):
                    errors.append(
                        f"cena {sid} #{eid}: SFX {cf} em {ct:.2f}s ausente ou desalinhado no mix (tolerância <= {SFX_TOLERANCE_SEC:.2f}s)"
                    )

    return errors, warnings, stats


def scaffold_from_project(project_dir, slug="video-2d"):
    comp_dir = os.path.join(project_dir, "compositions")
    if not os.path.isdir(comp_dir):
        comp_dir = os.path.join(project_dir, "scenes")
    scenes = []
    if os.path.isdir(comp_dir):
        for name in sorted(os.listdir(comp_dir)):
            if not name.endswith(".html") or name == "captions.html":
                continue
            sid = os.path.splitext(name)[0]
            with open(os.path.join(comp_dir, name), encoding="utf-8") as fh:
                text = fh.read()
            html_ids, clip_ids, _ = _extract_html_elements(text)
            elems = []
            for eid in sorted(clip_ids or html_ids):
                elems.append({
                    "id": eid,
                    "name": eid,
                    "type": "prop",
                    "animations": {
                        "entrance": {"type": "pop-in", "startSec": 0.0, "durationSec": 0.35},
                        "idle": {"type": "float", "startSec": 0.35, "endSec": 5.0},
                    },
                    "sfx": [
                        {"event": "entrance", "timeSec": 0.0, "sfx": "pop/pop-clean-v1.wav"}
                    ],
                })
            scenes.append({"id": sid, "startSec": 0.0, "endSec": 5.0, "elements": elems})
    return {
        "version": "1.0",
        "slug": slug,
        "format": "2d-hyperframes",
        "editFormat": "standard",
        "fps": 30,
        "durationSec": max(5.0, len(scenes) * 5.0),
        "scenes": scenes,
    }


def main():
    ap = argparse.ArgumentParser(description="Valida element-map.json para vídeos 2D.")
    ap.add_argument("map_path", nargs="?", help="Caminho para element-map.json")
    ap.add_argument("--project", help="Diretório do projeto HyperFrames (com compositions/ e index.html)")
    ap.add_argument("--sfx-timeline", help="JSON com lista de cues de SFX do mix")
    ap.add_argument("--scaffold", help="Gera rascunho de element-map.json a partir de um projeto HyperFrames")
    ap.add_argument("--slug", default="video-2d", help="Slug usado no --scaffold")
    ap.add_argument("--out", help="Arquivo de saída para --scaffold ou relatório JSON")
    args = ap.parse_args()

    if args.scaffold:
        draft = scaffold_from_project(args.scaffold, slug=args.slug)
        out_path = args.out or os.path.join(args.scaffold, "element-map.json")
        with open(out_path, "w", encoding="utf-8") as fh:
            json.dump(draft, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
        print(f"scaffold gerado: {out_path} ({len(draft['scenes'])} cenas)")
        return 0

    if not args.map_path or not os.path.isfile(args.map_path):
        print(f"FALHA element-map.json ausente: {args.map_path}", file=sys.stderr)
        return 1

    with open(args.map_path, encoding="utf-8") as fh:
        data = json.load(fh)
    sfx_tl = None
    if args.sfx_timeline:
        with open(args.sfx_timeline, encoding="utf-8") as fh:
            sfx_tl = json.load(fh)
    errors, warnings, stats = validate_element_map(data, project_dir=args.project, sfx_timeline=sfx_tl)

    report = {"ok": not errors, "errors": errors, "warnings": warnings, "stats": stats}
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(report, fh, ensure_ascii=False, indent=2)
            fh.write("\n")

    if errors:
        for e in errors:
            print("FALHA " + e)
        return 1

    print(
        f"ok: element-map válido ({stats['scenes']} cenas, {stats['elements']} elementos, "
        f"{stats['talkingCharacters']} personagens falantes, {stats['sfxCues']} cues de SFX)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
