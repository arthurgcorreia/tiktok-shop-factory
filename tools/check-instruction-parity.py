#!/usr/bin/env python3
"""Garante que AGENTS.md, cópias, comandos /2d /3d e docs não divergem nem voltam regra velha.

Uso: python tools/check-instruction-parity.py
"""
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

REQUIRED_FILES = [
    "AGENTS.md",
    "CLAUDE.md",
    "GEMINI.md",
    os.path.join(".cursor", "rules", "00-agents.mdc"),
    os.path.join(".claude", "commands", "3d.md"),
    os.path.join(".claude", "commands", "2d.md"),
    os.path.join("docs", "commands", "3d.md"),
    os.path.join("docs", "commands", "2d.md"),
    os.path.join("docs", "CAPA_PADRAO.md"),
    os.path.join("docs", "RUNPOD.md"),
    os.path.join("analytics", "GANCHOS.md"),
    os.path.join("analytics", "ganchos.json"),
    os.path.join(".githooks", "pre-commit"),
    os.path.join(".githooks", "pre-push"),
    os.path.join("scripts", "install-hooks.sh"),
    os.path.join(".github", "workflows", "factory-guards.yml"),
]

INSTRUCTION_GLOBS_ROOTS = [
    "AGENTS.md",
    "CLAUDE.md",
    "GEMINI.md",
    "README.md",
    "CONTRIBUTING.md",
    os.path.join(".cursor", "rules"),
    os.path.join(".claude", "commands"),
    os.path.join("docs"),
    os.path.join("templates"),
    os.path.join("orchestrator"),
]

FORBIDDEN_IN_INSTRUCTIONS = [
    ("Não existem comandos `/2d` nem `/3d`", "comandos /2d e /3d agora existem"),
    ("Não existem comandos /2d nem /3d", "comandos /2d e /3d agora existem"),
    ("de preferência conferido no Creator Search Insights", "CSI não pode ser sugerido"),
    ("verified true só se conferido no Creator Search Insights", "CSI não pode ser exigido"),
    ("Termo de busca = o termo REAL", "searchTerm deixou de ser obrigatório"),
    ("o produto em 3D, a peça escondida", "produto recriado em 3D é proibido desde 24/12/2026 (use a foto original real)"),
]

# Desde 24/12/2026 (08:42 BRT, pedido do Arthur): proibido recriar/modelar o produto em código (2D e 3D)
# e proibido mostrar partes internas inexistentes do produto; o produto aparece só pela foto original real.
REAL_PRODUCT_RULE = "PROIBIDO recriar ou modelar o produto em código"
REAL_PRODUCT_FILES = [
    "AGENTS.md",
    os.path.join("docs", "FORMATO_3D_PADRAO.md"),
    os.path.join("docs", "FORMATO_2D_PADRAO.md"),
    os.path.join("docs", "PRE_RENDER_CHECKLIST.md"),
    os.path.join("docs", "commands", "3d.md"),
    os.path.join("docs", "commands", "2d.md"),
]

REQUIRED_IN_AGENTS = [
    "corda-pular-3d-v1",
    "padrão do que já deu certo",
    "CstacWqMhJQlnfLPxRG4",
    "eleven_v4",
    "RUNPOD_API_KEY",
    "--backend runpod",
    "cover.jpg",
    "docs/CAPA_PADRAO.md",
    "/3d",
    "/2d",
    "tiktok-shop-app-eta.vercel.app",
    "core.hooksPath .githooks",
    "Sem poluição visual",
    "720x1280",
    "duplo sentido",
    "analytics/GANCHOS.md",
    "--original",
    "Elenco multi-voz",
    "voiceSegments",
    "tS45q0QcrDHqHoaWdCDR",
]


def _read(rel):
    path = os.path.join(REPO, rel)
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def _iter_instruction_files():
    for rel in INSTRUCTION_GLOBS_ROOTS:
        path = os.path.join(REPO, rel)
        if os.path.isfile(path):
            yield rel
            continue
        if not os.path.isdir(path):
            continue
        for root, _, files in os.walk(path):
            for name in files:
                if name.endswith((".md", ".mdc", ".txt")):
                    full = os.path.join(root, name)
                    yield os.path.relpath(full, REPO)


def check():
    errors = []
    for rel in REQUIRED_FILES:
        if not os.path.isfile(os.path.join(REPO, rel)):
            errors.append("arquivo obrigatório ausente: %s" % rel)
    agents = _read("AGENTS.md") or ""
    for needle in REQUIRED_IN_AGENTS:
        if needle not in agents:
            errors.append("AGENTS.md sem trecho obrigatório: %s" % needle)
    for rel in REAL_PRODUCT_FILES:
        if REAL_PRODUCT_RULE not in (_read(rel) or ""):
            errors.append("%s sem a regra de 24/12/2026: %s" % (rel, REAL_PRODUCT_RULE))
    if "Eu sei que você..." not in agents and "Eu sei que você" not in agents:
        errors.append("AGENTS.md precisa registrar a proibição da abertura fixa")
    copies = {
        "CLAUDE.md": _read("CLAUDE.md") or "",
        "GEMINI.md": _read("GEMINI.md") or "",
        os.path.join(".cursor", "rules", "00-agents.mdc"): _read(os.path.join(".cursor", "rules", "00-agents.mdc")) or "",
    }
    for rel, body in copies.items():
        if agents and agents not in body:
            errors.append("%s não espelha AGENTS.md (rode python scripts/sync_agent_docs.py)" % rel)
    cmd3_docs = _read(os.path.join("docs", "commands", "3d.md"))
    cmd2_docs = _read(os.path.join("docs", "commands", "2d.md"))
    cmd3_claude = _read(os.path.join(".claude", "commands", "3d.md"))
    cmd2_claude = _read(os.path.join(".claude", "commands", "2d.md"))
    if cmd3_docs and cmd3_claude and cmd3_docs != cmd3_claude:
        errors.append(".claude/commands/3d.md diverge de docs/commands/3d.md")
    if cmd2_docs and cmd2_claude and cmd2_docs != cmd2_claude:
        errors.append(".claude/commands/2d.md diverge de docs/commands/2d.md")
    for rel in _iter_instruction_files():
        body = _read(rel) or ""
        for needle, why in FORBIDDEN_IN_INSTRUCTIONS:
            if needle in body:
                errors.append("%s: %s (%s)" % (rel, why, needle))
        if rel.replace("\\", "/").startswith("docs/commands/") or rel.replace("\\", "/").startswith(".claude/commands/"):
            if "Creator Search Insights" in body and "Não peça Creator Search Insights" not in body:
                errors.append("%s ainda instrui Creator Search Insights" % rel)
    val = _read(os.path.join("tools", "validate-deliverable.mjs")) or ""
    if 'chk(s(d.searchTerm), "searchTerm presente")' in val:
        errors.append("validate-deliverable.mjs ainda exige searchTerm")
    brief = _read(os.path.join("templates", "contracts", "BRIEF_research.md")) or ""
    if "Creator Search Insights" in brief and "Não" not in brief:
        errors.append("BRIEF_research.md ainda cita Creator Search Insights")
    return errors


def main():
    errors = check()
    for err in errors:
        print("FALHA " + err)
    if errors:
        print("%d falha(s) de paridade" % len(errors))
        return 1
    print("ok: AGENTS.md, cópias, comandos /2d /3d e guards em paridade")
    return 0


if __name__ == "__main__":
    sys.exit(main())
