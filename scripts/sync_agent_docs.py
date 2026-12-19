#!/usr/bin/env python3
"""Espelha AGENTS.md (fonte única) em CLAUDE.md, GEMINI.md e .cursor/rules/00-agents.mdc.
Também copia docs/commands/{3d,2d}.md para .claude/commands/.
Uso: python scripts/sync_agent_docs.py [--check]   (--check falha se alguma cópia estiver desatualizada)"""
import os, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HDR = "<!-- Cópia gerada de AGENTS.md por scripts/sync_agent_docs.py. NÃO edite aqui: edite AGENTS.md. -->\n\n"
MDC = """---
description: Regras do TikTok Shop Factory (fonte única: AGENTS.md na raiz). Sempre aplicar.
alwaysApply: true
---
<!-- Gerado por scripts/sync_agent_docs.py a partir de @AGENTS.md. NÃO edite aqui. -->
Leia e siga @AGENTS.md (regras), @CONTRIBUTING.md (commit + push obrigatório) e, para vídeo, @docs/FORMATO_3D_PADRAO.md e @docs/SFX_STANDARD.md.

"""


def targets():
    src = open(os.path.join(REPO, "AGENTS.md"), encoding="utf-8").read()
    out = {"CLAUDE.md": HDR + src, "GEMINI.md": HDR + src, os.path.join(".cursor", "rules", "00-agents.mdc"): MDC + src}
    for name in ("3d.md", "2d.md"):
        src_cmd = os.path.join(REPO, "docs", "commands", name)
        if os.path.isfile(src_cmd):
            out[os.path.join(".claude", "commands", name)] = open(src_cmd, encoding="utf-8").read()
    return out


def main():
    check = "--check" in sys.argv
    bad = []
    for rel, body in targets().items():
        p = os.path.join(REPO, rel)
        cur = open(p, encoding="utf-8").read() if os.path.isfile(p) else None
        if cur != body:
            if check: bad.append(rel)
            else:
                os.makedirs(os.path.dirname(p) or REPO, exist_ok=True)
                with open(p, "w", encoding="utf-8", newline="\n") as f: f.write(body)
                print("atualizado:", rel)
    if bad:
        print("desatualizado(s):", ", ".join(bad), "-> rode: python scripts/sync_agent_docs.py"); return 1
    print("ok: CLAUDE.md, GEMINI.md, .cursor/rules e .claude/commands em dia com AGENTS.md"); return 0


if __name__ == "__main__":
    sys.exit(main())
