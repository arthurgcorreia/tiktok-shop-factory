"""Liga LEARNINGS.md ao roteiro e ao validador. Sem aprendizados, não reprova nada."""
import json
import os
import re
import sys

from tools.tiktok_insights.paths import GATE_FROM, analytics_dir
from tools.tiktok_insights.reports import brief_markdown


def load_learnings():
    path = os.path.join(analytics_dir(), "learnings.json")
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _blob(value):
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return " ".join(_blob(item) for item in value)
    if isinstance(value, dict):
        return " ".join(_blob(item) for item in value.values())
    return str(value)


def notes_text(document):
    parts = [
        _blob(document.get("retentionFixes")),
        _blob(document.get("prerenderNotes")),
        _blob(document.get("retentionReport")),
    ]
    checks = document.get("checks")
    if isinstance(checks, dict):
        for item in checks.values():
            if isinstance(item, dict):
                parts.append(str(item.get("note") or ""))
            else:
                parts.append(str(item or ""))
    return " ".join(parts).lower()


def retention_errors(document, created_at):
    if str(created_at or "9999") < GATE_FROM:
        return []
    recurring = load_learnings().get("recurring") or []
    if not recurring:
        return []
    text = notes_text(document)
    errors = []
    for item in recurring[:3]:
        needles = [str(n).lower() for n in item.get("needles") or [] if str(n).strip()]
        if needles and not any(needle in text for needle in needles):
            errors.append(
                "notas não dizem como este vídeo corrige o momento fraco: %s (veja analytics/LEARNINGS.md; use uma de: %s)"
                % (item.get("label") or item.get("id"), ", ".join(needles))
            )
    return errors


def script_errors(script):
    return retention_errors(script, script.get("createdAt"))


def deliverable_errors(deliverable):
    return retention_errors(deliverable, deliverable.get("createdAt"))


def section_markdown():
    return brief_markdown().strip() + "\n"


def inject_brief(path):
    if not path or not os.path.isfile(path):
        return
    block = "<!-- RETENCAO:INICIO -->\n%s\n<!-- RETENCAO:FIM -->\n" % section_markdown().strip()
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    if "<!-- RETENCAO:INICIO -->" in text and "<!-- RETENCAO:FIM -->" in text:
        text = re.sub(r"<!-- RETENCAO:INICIO -->.*?<!-- RETENCAO:FIM -->\n?", block, text, count=1, flags=re.S)
    else:
        if text and not text.endswith("\n"):
            text += "\n"
        text += "\n" + block
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) != 1:
        print("uso: python -m tools.tiktok_insights.gate <pasta-do-deliverable>", file=sys.stderr)
        return 2
    path = os.path.join(argv[0], "deliverable.json")
    try:
        with open(path, encoding="utf-8") as handle:
            deliverable = json.load(handle)
    except (OSError, ValueError) as exc:
        print("FALHA deliverable.json ausente ou inválido (%s)" % exc)
        return 1
    errors = deliverable_errors(deliverable)
    if errors:
        for error in errors:
            print("FALHA " + error)
        return 1
    if load_learnings().get("recurring") and str(deliverable.get("createdAt") or "9999") >= GATE_FROM:
        print("ok retenção: notas cobrem os momentos fracos recorrentes")
    else:
        print("ok retenção sem exigência nesta entrega")
    return 0


if __name__ == "__main__":
    sys.exit(main())
