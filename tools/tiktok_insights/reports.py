"""Relatórios em pt-BR: insights do vídeo, BASELINE e LEARNINGS."""
import json
import os
import re
from datetime import datetime, timedelta, timezone

from tools.tiktok_insights.curve import MOMENT_NEEDLES, analyze

try:
    from zoneinfo import ZoneInfo
    BRT = ZoneInfo("America/Sao_Paulo")
except Exception:
    BRT = timezone(timedelta(hours=-3))


_REMOVED_HOOK_LABEL = re.compile(
    r"\s*(?:de|com)\s+" + "duplo" + r"\s+sentido(?:\s+(?:indireto|adulto|leve))*"
    r"(?:\s+em\s+'[^']*'(?:\s*/\s*'[^']*')*)?",
    re.IGNORECASE,
)


def _strip_removed_hook_label(text):
    if not text:
        return text
    return _REMOVED_HOOK_LABEL.sub("", text)


def parse_dt(value):
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=BRT)
    text = str(value).strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=BRT)
    return parsed


def pct(frac, digits=0):
    if frac is None:
        return "—"
    value = float(frac) * 100
    if digits == 0 and abs(value - round(value)) < 0.05:
        return "%d%%" % round(value)
    rendered = ("%." + str(max(digits, 1)) + "f") % value
    return rendered.replace(".", ",") + "%"


def num(value, digits=1):
    if value is None:
        return "—"
    return ("%." + str(digits) + "f") % float(value)


def num_br(value, digits=1):
    return num(value, digits).replace(".", ",")


def sec(value):
    if value is None:
        return "—"
    text = ("%.1f" % float(value)).replace(".", ",")
    if text.endswith(",0"):
        text = text[:-2]
    return text + " s"


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text if text.endswith("\n") else text + "\n")


def _dump(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(tmp, path)


def summarize(slug, post, snapshot, ctx):
    points = (snapshot or {}).get("retention") or []
    ctx = dict(ctx or {})
    duration = ctx.get("duration") or (post or {}).get("durationS") or (snapshot or {}).get("durationS")
    if ctx.get("productRevealT") is None and ctx.get("productRevealPct") and duration:
        ctx["productRevealT"] = float(ctx["productRevealPct"]) * float(duration)
    math = analyze(points, ctx, duration, ctx.get("events"))
    summary = {
        "slug": slug,
        "caption": (post or {}).get("caption") or (ctx or {}).get("caption") or "",
        "views": (snapshot or {}).get("videoViews"),
        "avgWatch": (snapshot or {}).get("averageTimeWatched"),
        "fullWatch": (snapshot or {}).get("fullVideoWatchedRate"),
        "publishedAt": (post or {}).get("publishedAt"),
        "postId": (post or {}).get("tiktokPostId"),
        "shareUrl": (post or {}).get("shareUrl"),
        "matchConfidence": (post or {}).get("matchConfidence"),
        "matchSource": (post or {}).get("matchSource"),
        "slot": (snapshot or {}).get("slot"),
        "early": bool((snapshot or {}).get("early")),
        "ageHours": (snapshot or {}).get("ageHours"),
        "firstScene": math["firstScene"] or (ctx or {}).get("hookNote") or "",
        "hasTimeline": math["hasTimeline"],
        **math,
    }
    summary["firstScene"] = _strip_removed_hook_label(summary["firstScene"])
    return summary


def _drop_line(drop):
    scene = ""
    if drop.get("sceneId"):
        scene = " Cena `%s` — %s." % (drop["sceneId"], drop.get("sceneDesc") or "")
    elif drop.get("sceneDesc"):
        scene = " " + drop["sceneDesc"]
    events = drop.get("events") or []
    extra = ""
    if events:
        extra = " Perto dali: " + "; ".join("%s %s (%s)" % (sec(e["t"]), e["type"], e["label"]) for e in events[:3]) + "."
    return "- **%s → %s** (−%s): %s → %s.%s%s" % (
        sec(drop["fromS"]), sec(drop["toS"]), pct(drop["drop"]), pct(drop["fromPct"]), pct(drop["toPct"]), scene, extra,
    )


def video_markdown(summary):
    lines = [
        "# Retenção — %s" % summary["slug"],
        "",
        "## O que a retenção mostrou",
        "",
        "- Post: `%s`" % (summary.get("postId") or "—"),
        "- Legenda que foi ao ar: %s" % (summary.get("caption") or "—"),
        "- Publicado em: %s" % (summary.get("publishedAt") or "—"),
        "- Views: %s · tempo médio: %s · viram até o fim: %s" % (
            summary.get("views") if summary.get("views") is not None else "—",
            sec(summary.get("avgWatch")),
            pct(summary.get("fullWatch"), 1),
        ),
        "- No segundo 1 ainda estão %s (saíram %s). No segundo 2: %s. No segundo 3: %s." % (
            pct(summary.get("at1")), pct(summary.get("dropAt1")), pct(summary.get("at2")), pct(summary.get("at3")),
        ),
        "- Snapshot: `%s`%s" % (summary.get("slot") or "—", " (lido antes de completar 48 h; o de 7 dias fica para o job)" if summary.get("early") else ""),
    ]
    if summary.get("firstScene"):
        lines.append("- Primeira cena: %s" % summary["firstScene"])
    if not summary.get("hasTimeline"):
        lines.append("- Sem `timeline.json` neste slug: os momentos abaixo usam o relógio (0–2 s, 3–6 s, CTA no fim) e a nota do deliverable, quando existe.")
    lines += ["", "### Momentos-chave", ""]
    for moment in summary.get("moments") or []:
        scene = (" — `%s` %s" % (moment["sceneId"], moment["sceneDesc"])) if moment.get("sceneId") else ""
        lines.append("- **%s** (%s–%s): %s → %s, queda %s%s" % (
            moment["label"], sec(moment["start"]), sec(moment["end"]),
            pct(moment.get("atStart")), pct(moment.get("atEnd")), pct(moment.get("drop")), scene,
        ))
    lines += ["", "### Maiores quedas", ""]
    if summary.get("topDrops"):
        lines += [_drop_line(d) for d in summary["topDrops"]]
    else:
        lines.append("- Curva sem queda relevante.")
    if summary.get("scenes"):
        lines += ["", "### Queda por cena", "", "| Cena | Intervalo | Queda |", "|---|---|---|"]
        for scene in summary["scenes"]:
            lines.append("| `%s` %s | %s–%s | %s |" % (
                scene.get("id") or "—", (scene.get("desc") or "").replace("|", "/"),
                sec(scene["start"]), sec(scene["end"]), pct(scene["drop"]),
            ))
    lines.append("")
    return "\n".join(lines)


def _pick(summaries, key, reverse=True):
    rows = [s for s in summaries if s.get(key) is not None]
    if not rows:
        return None
    return sorted(rows, key=lambda s: s[key], reverse=reverse)[0]


def hook_rules(summaries):
    """Observações do gancho, tiradas do melhor e do pior primeiro segundo.

    Desde 18/12/2026 (pedido do Arthur) são observações do que os dados mostraram, não regras:
    nenhuma frase ou tipo de abertura é obrigatório ou proibido.
    """
    rows = [s for s in summaries if s.get("dropAt1") is not None and s.get("at1") is not None]
    if not rows:
        return []
    drops = [s["dropAt1"] for s in rows]
    below = [s for s in rows if (s.get("at2") or 1) < 0.5]
    ordered = sorted(rows, key=lambda s: (s["at1"], s.get("avgWatch") or 0))
    best = ordered[-1]
    worst = ordered[0]
    second = ordered[-2] if len(ordered) > 1 else None
    peers = [s for s in ordered[1:] if abs(s["at1"] - worst["at1"]) < 0.005]
    held = [s for s in rows if (s.get("at1") or 0) >= 0.6]
    collapse = max(held, key=lambda s: (s["at1"] - (s.get("at2") or 0))) if held else None
    lines = [
        "Cada vídeo já postado perde de %s a %s dos espectadores no primeiro segundo." % (pct(min(drops)), pct(max(drops))),
        "Aos 2 s, %d de %d vídeos estão abaixo da metade. O gancho (primeiro frame + os 2 primeiros segundos) é o momento fraco número 1 do catálogo." % (len(below), len(rows)),
        "Melhor gancho até aqui: `%s` — %s ainda assistem em 1 s, %s em 2 s, média %s. Legenda que foi ao ar: \"%s\"." % (
            best["slug"], pct(best["at1"]), pct(best.get("at2")), sec(best.get("avgWatch")), best.get("caption") or "",
        ),
    ]
    if best.get("firstScene"):
        lines.append("Primeira cena desse vídeo: %s." % best["firstScene"])
    if second and second["slug"] != best["slug"]:
        lines.append("O segundo melhor é `%s` (%s em 1 s). Legenda: \"%s\". %s" % (
            second["slug"], pct(second["at1"]), second.get("caption") or "",
            ("Primeira cena: " + second["firstScene"]) if second.get("firstScene") else "",
        ))
    peer_bits = ["`%s` (%s em 1 s, média %s)" % (s["slug"], pct(s["at1"]), sec(s.get("avgWatch"))) for s in peers]
    lines.append("Piores ganchos: `%s` (%s em 1 s, média %s)%s. Legenda: \"%s\"." % (
        worst["slug"], pct(worst["at1"]), sec(worst.get("avgWatch")),
        ("; no mesmo patamar: " + ", ".join(peer_bits)) if peer_bits else "",
        worst.get("caption") or "",
    ))
    for row in [worst] + peers:
        if row.get("firstScene"):
            lines.append("Primeira cena de `%s`: %s." % (row["slug"], row["firstScene"]))
        elif row.get("caption") and row["slug"] != worst["slug"]:
            lines.append("Legenda de `%s`: \"%s\"." % (row["slug"], row["caption"]))
    lines += [
        'Observação 1 — primeiro frame (o que os dados mostraram, não é fórmula): os vídeos que abriram em close 3D estranho de uma coisa que a pessoa já tem e que está errada (tecido com bolinha, fibra suja do sofá) ficaram em cerca de 70% em 1 s. Os que abriram no miolo abstrato do aparelho, em packshot, em preço, em "por menos do que você imagina", em Natal-oferta ou na palavra "kit" como assunto ficaram em cerca de 36%. A abertura segue o padrão do que já deu certo e a referência de cada vídeo.',
        'Observação 2 — frase dos 2 primeiros segundos (o que os dados mostraram, não é modelo): entre os melhores, a legenda publicada foi "%s" e a do segundo melhor está acima. A legenda do pior gancho foi "%s". Não há frase fixa de abertura.' % (
            best.get("caption") or "", worst.get("caption") or "",
        ),
        "Observação 3 — segundo 2: `%s` ainda tem %s aos 2 s; `%s` cai para %s." % (
            best["slug"], pct(best.get("at2")), worst["slug"], pct(worst.get("at2")),
        ),
    ]
    if collapse and collapse["slug"] != best["slug"]:
        lines.append(
            "O frame 1 sozinho não segurou: `%s` ainda tem %s em 1 s e cai para %s em 2 s."
            % (collapse["slug"], pct(collapse["at1"]), pct(collapse.get("at2")))
        )
    lines += [
        'Observação 4 — desde 18/12/2026 (pedido do Arthur) o gancho segue o padrão do que já deu certo, sem frase fixa: o vídeo que viralizou, `corda-pular-3d-v1`, é informativo e de curiosidade e abre falando "Como funciona uma corda de pular com rolamento?". Quanto menos parecer anúncio, melhor.',
        "Observação 5 — personagem: nos vídeos lidos, o personagem entra depois do gancho (por volta de 3 s). `%s` está em %s aos 3 s: se o primeiro segundo já foi embora, o boneco não é visto." % (
            worst["slug"], pct(worst.get("at3")),
        ),
    ]
    return lines


def recurring_moments(summaries):
    buckets = {}
    for summary in summaries:
        seen = set()
        for drop in summary.get("topDrops") or []:
            mid = drop.get("moment") or "other"
            if mid in seen or mid == "other":
                continue
            seen.add(mid)
            buckets.setdefault(mid, []).append(drop.get("drop") or 0)
    ranked = []
    for mid, drops in buckets.items():
        if len(drops) < 2 and mid != "hook":
            continue
        if mid == "hook" and not drops:
            continue
        ranked.append({
            "id": mid,
            "label": {
                "hook": "gancho (0–2 s)",
                "character": "entrada do personagem",
                "product": "revelação do produto",
                "cta": "CTA / final",
            }.get(mid, mid),
            "videos": len(drops),
            "avgDrop": sum(drops) / len(drops),
            "needles": MOMENT_NEEDLES.get(mid, [mid]),
        })
    ranked.sort(key=lambda item: (-item["videos"], -item["avgDrop"]))
    if not any(item["id"] == "hook" for item in ranked) and summaries:
        hook_drops = [s["dropAt1"] for s in summaries if s.get("dropAt1") is not None]
        if hook_drops:
            ranked.insert(0, {
                "id": "hook",
                "label": "gancho (0–2 s)",
                "videos": len(hook_drops),
                "avgDrop": sum(hook_drops) / len(hook_drops),
                "needles": MOMENT_NEEDLES["hook"],
            })
    return ranked[:3]


def baseline_markdown(summaries, pending, generated_at, source):
    rows = sorted([s for s in summaries if s.get("at1") is not None], key=lambda s: -s["at1"])
    lines = [
        "# Baseline de retenção",
        "",
        "Gerado em %s. Fonte: %s." % (generated_at, source or "curvas importadas"),
        "",
        "Conta @farodeprodutos. Nove vídeos lidos no TikTok Studio em 16/12/2026 estão na faixa de 1–3 dias: a curva atual foi gravada como `snapshot-48h`. O `snapshot-7d` fica para o job diário, quando o post completar 7 dias (ou quando a API devolver a curva final).",
        "",
        "## O que a retenção mostrou",
        "",
    ]
    lines += hook_rules(rows)
    lines += [
        "",
        "## Por vídeo (ordenado por quem ainda assiste em 1 s)",
        "",
        "| Slug | Views | Média | Em 1 s | Em 2 s | Saída no 1º s | Post |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    for row in rows:
        lines.append("| `%s` | %s | %s | %s | %s | %s | `%s` |" % (
            row["slug"],
            row.get("views") if row.get("views") is not None else "—",
            sec(row.get("avgWatch")),
            pct(row.get("at1")),
            pct(row.get("at2")),
            pct(row.get("dropAt1")),
            row.get("postId") or "—",
        ))
    lines += ["", "## Maiores quedas mapeadas na cena", ""]
    for row in rows:
        top = (row.get("topDrops") or [None])[0]
        if not top:
            continue
        where = ("`%s` %s" % (top.get("sceneId"), top.get("sceneDesc"))) if top.get("sceneId") else (row.get("firstScene") or "sem timeline")
        lines.append("- `%s`: −%s entre %s e %s. %s" % (
            row["slug"], pct(top["drop"]), sec(top["fromS"]), sec(top["toS"]), where,
        ))
    lines += ["", "## Entregas ainda sem post (a rotina diária tenta de novo)", ""]
    if not pending:
        lines.append("- Nenhuma.")
    for item in pending:
        lines.append("- `%s`: %s" % (item["slug"], item.get("reason") or "sem post casado"))
    lines.append("")
    return "\n".join(lines)


def learnings_markdown(summaries, pending, generated_at):
    rules = hook_rules(summaries)
    recurring = recurring_moments(summaries)
    lines = [
        "# Aprendizados de retenção",
        "",
        "Atualizado em %s. Este arquivo é obrigatório em todo vídeo novo: research, roteiro e cenas leem isto antes de produzir. Um clone novo do `main` já traz o baseline." % generated_at,
        "",
        "## O que a retenção mostrou",
        "",
    ]
    lines += rules or ["Ainda não há curva. Quando `analytics/` receber a primeira leitura, as regras do gancho entram aqui."]
    lines += ["", "## Momentos fracos que se repetem", ""]
    if not recurring:
        lines.append("- Ainda sem repetição entre vídeos.")
    for item in recurring:
        lines.append("- **%s** — em %d vídeo(s), queda média %s no trecho. O roteiro novo tem que dizer, nas notas, como este vídeo corrige isso (basta uma destas palavras: %s)." % (
            item["label"], item["videos"], pct(item["avgDrop"]), ", ".join(item["needles"]),
        ))
    lines += ["", "## Ainda sem post ou sem curva", ""]
    if not pending:
        lines.append("- Nenhuma entrega pendente.")
    for item in pending:
        lines.append("- `%s`: %s" % (item["slug"], item.get("reason") or "pendente"))
    lines += [
        "",
        "O job diário (09:00 America/Sao_Paulo) relê a conta, casa entrega sem post e, no 7º dia, grava `snapshot-7d` sem apagar o de 48 h.",
        "",
    ]
    return "\n".join(lines), rules, recurring


def brief_markdown():
    from tools.tiktok_insights.paths import analytics_dir
    path = os.path.join(analytics_dir(), "learnings.json")
    data = None
    try:
        data = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        data = None
    lines = ["## O que a retenção mostrou", ""]
    rules = (data or {}).get("rules") or []
    if not rules:
        lines.append("Ainda não há curva em `analytics/LEARNINGS.md`. Enquanto isso, o gancho segue o padrão do que já deu certo e a referência de cada vídeo, sem frase fixa (`analytics/GANCHOS.md`).")
    else:
        lines.append("Leia `analytics/LEARNINGS.md` e `analytics/BASELINE.md`. Este vídeo precisa corrigir, por escrito nas notas (`checks` / `retentionFixes` / `prerenderNotes`):")
        lines.append("")
        for rule in rules:
            lines.append("- " + rule)
    lines.append("")
    return "\n".join(lines)


def write_status(analytics, state, detail):
    checked = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    text = "\n".join([
        "# Insights de retenção",
        "",
        "Estado: %s" % state,
        "",
        detail.strip(),
        "",
        "Última checagem: %s" % checked,
        "",
    ])
    _write(os.path.join(analytics, "STATUS.md"), text)
    _dump(os.path.join(analytics, "status.json"), {"state": state, "detail": detail.strip(), "checkedAt": checked})
