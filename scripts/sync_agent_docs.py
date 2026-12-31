#!/usr/bin/env python3
"""Garante que AGENTS.md é o único arquivo padrão de regras e sincroniza /2d e /3d portáteis.

Fonte única da verdade dos comandos: docs/commands/2d.md e docs/commands/3d.md.
Gera/valida wrappers finos portáteis para qualquer ferramenta de IA que clonar o repo:
- .claude/commands/{2d,3d}.md          (Claude Code slash commands)
- .claude/skills/{2d,3d}/SKILL.md      (Claude Code skills)
- .cursor/commands/{2d,3d}.md          (Cursor slash commands)
- .agents/skills/{2d,3d}/SKILL.md      (Codex / OpenAI / Agent Skills padrão)
- .gemini/commands/{2d,3d}.toml        (Gemini CLI slash commands)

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

SKILL_META = {
    "2d": {
        "title": "/2d — Produção de vídeo 2D TikTok Shop",
        "description": (
            "Produz vídeo 2D TikTok Shop (HyperFrames) a partir de um link do TikTok replicando a referência, "
            "com mapa obrigatório de elementos (element-map.json), 100% dos elementos animados com propósito (zero estáticos e sem tremor constante), "
            "SFX em toda animação, produto só em foto original real e QA completo."
        ),
    },
    "3d": {
        "title": "/3d — Produção de vídeo 3D TikTok Shop",
        "description": (
            "Produz vídeo 3D TikTok Shop (Blender + RunPod) no padrão único 100% 3D (3 vídeos/dia): historinha original "
            "identificável com personagens com personalidade (contracts/story.json), reuso e evolução da biblioteca "
            "paramétrica library/3d/, sub-componentes 100% animados, massinha original limpa e colorida, easter eggs sutis de meme BR, "
            "bonequinhos simples de massinha como elenco padrão desde 30/12/2026 15:21 BRT, movimento simples e suave, mapa de atuação isolado e leve v2.0, zero flutuação, malícia leve TikTok-safe, produto só em imagens oficiais originais, SFX em todo movimento e revisão final obrigatória via /watch."
        ),
    },
    "watch": {
        "title": "/watch — Revisão crítica assistindo o vídeo inteiro",
        "description": (
            "Assiste um vídeo local (frames + transcrição alinhados na linha do tempo via ffmpeg + faster-whisper, "
            "vendored de bradautomates/claude-video MIT) e produz revisão crítica obrigatória em qa/watch-review.md."
        ),
    },
}


def parallel_rule_files():
    return [rel for rel in PARALLEL_RULE_FILES if os.path.lexists(os.path.join(REPO, rel))]


def _skill_wrapper(key):
    meta = SKILL_META[key]
    return (
        "---\n"
        f"name: {key}\n"
        f"description: {meta['description']}\n"
        "argument-hint: <link-do-tiktok>\n"
        "---\n\n"
        f"# {meta['title']}\n\n"
        "<!-- Wrapper portátil gerado por scripts/sync_agent_docs.py. Fonte única: docs/commands/{key}.md + AGENTS.md. -->\n\n"
        f"Link/argumento recebido: `$ARGUMENTS`\n\n"
        f"1. Leia integralmente `AGENTS.md` e `docs/commands/{key}.md` antes de agir.\n"
        f"2. Siga todos os passos obrigatórios de `docs/commands/{key}.md` usando o argumento/link recebido.\n"
        f"3. Se o usuário não passou link, peça o link do vídeo viral do TikTok (carrinho laranja do TikTok Shop, mais de 10.000 curtidas verificadas e animação 3D ou 2D) ou confirme `--original --slug <slug>`.\n"
    ).replace("{key}", key)


def _cursor_wrapper(key):
    meta = SKILL_META[key]
    return (
        f"# {meta['title']}\n\n"
        f"<!-- Wrapper portátil gerado por scripts/sync_agent_docs.py. Fonte única: docs/commands/{key}.md + AGENTS.md. -->\n\n"
        f"Argumento / link do TikTok: `$ARGUMENTS`\n\n"
        f"Leia integralmente `AGENTS.md` e `docs/commands/{key}.md` e execute o fluxo completo para o link/argumento informado.\n"
    )


def _gemini_toml(key):
    meta = SKILL_META[key]
    desc = meta["description"].replace('"', '\"')
    return (
        f'# Wrapper portátil gerado por scripts/sync_agent_docs.py. Fonte única: docs/commands/{key}.md + AGENTS.md.\n'
        f'description = "{desc}"\n'
        'prompt = """\n'
        f'Execute o fluxo /{key} do repositório tiktok-shop-factory para o link/argumento: {{{{args}}}}\n\n'
        f'1. Leia integralmente AGENTS.md e docs/commands/{key}.md.\n'
        f'2. Cumpra todas as regras obrigatórias, validações e portões de QA descritos em docs/commands/{key}.md.\n'
        '"""\n'
    )


def targets():
    out = {}
    for key in ("3d", "2d", "watch"):
        src_cmd = os.path.join(REPO, "docs", "commands", f"{key}.md")
        if os.path.isfile(src_cmd):
            body = open(src_cmd, encoding="utf-8").read()
            out[os.path.join(".claude", "commands", f"{key}.md")] = body
            out[os.path.join(".claude", "skills", key, "SKILL.md")] = _skill_wrapper(key)
            out[os.path.join(".cursor", "commands", f"{key}.md")] = _cursor_wrapper(key)
            out[os.path.join(".agents", "skills", key, "SKILL.md")] = _skill_wrapper(key)
            out[os.path.join(".gemini", "commands", f"{key}.toml")] = _gemini_toml(key)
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
    print("ok: AGENTS.md é o único arquivo padrão de regras; /2d e /3d portáteis em dia com docs/commands")
    return 0


if __name__ == "__main__":
    sys.exit(main())
