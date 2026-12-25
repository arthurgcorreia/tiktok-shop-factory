#!/usr/bin/env python3
"""AGENTS.md é o ÚNICO arquivo padrão de regras (desde 25/12/2026, pedido do Arthur).

Este script NÃO gera mais cópias de AGENTS.md (CLAUDE.md, GEMINI.md e .cursor/rules/00-agents.mdc foram removidos).
Ele só copia docs/commands/{3d,2d}.md para .claude/commands/ e falha se algum arquivo paralelo de regras reaparecer.
Uso: python scripts/sync_agent_docs.py [--check]
"""
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Arquivos paralelos de regras de IA que duplicariam AGENTS.md: proibidos.
PARALLEL_RULE_FILES = [
    "CLAUDE.md",
    "GEMINI.md",
    ".cursorrules",
    ".windsurfrules",
    ".clinerules",
    os.path.join(".cursor", "rules", "00-agents.mdc"),
    os.path.join(".claude", "CLAUDE.md"),
    os.path.join(".github", "copilot-instructions.md"),
]


def parallel_rule_files():
    return [rel for rel in PARALLEL_RULE_FILES if os.path.lexists(os.path.join(REPO, rel))]


def targets():
    out = {}
    for name in ("3d.md", "2d.md"):
        src_cmd = os.path.join(REPO, "docs", "commands", name)
        if os.path.isfile(src_cmd):
            out[os.path.join(".claude", "commands", name)] = open(src_cmd, encoding="utf-8").read()
    return out


def main():
    check = "--check" in sys.argv
    bad = []
    for rel in parallel_rule_files():
        bad.append("%s é um arquivo paralelo de regras: AGENTS.md é o único padrão (remova %s)" % (rel, rel))
    for rel, body in targets().items():
        p = os.path.join(REPO, rel)
        cur = open(p, encoding="utf-8").read() if os.path.isfile(p) else None
        if cur != body:
            if check:
                bad.append(rel + " desatualizado -> rode: python scripts/sync_agent_docs.py")
            else:
                os.makedirs(os.path.dirname(p) or REPO, exist_ok=True)
                with open(p, "w", encoding="utf-8", newline="\n") as f:
                    f.write(body)
                print("atualizado:", rel)
    if bad:
        for b in bad:
            print("FALHA " + b)
        return 1
    print("ok: AGENTS.md é o único arquivo padrão de regras; .claude/commands em dia com docs/commands")
    return 0


if __name__ == "__main__":
    sys.exit(main())
