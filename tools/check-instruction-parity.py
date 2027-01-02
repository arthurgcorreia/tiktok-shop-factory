#!/usr/bin/env python3
"""Garante que AGENTS.md, cópias, comandos /2d /3d e docs não divergem nem voltam regra velha.

Uso: python tools/check-instruction-parity.py
"""
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

REQUIRED_FILES = [
    "AGENTS.md",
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
    os.path.join("library", "3d", "registry.json"),
    os.path.join("library", "3d", "registry.schema.json"),
    os.path.join("library", "3d", "api.py"),
    os.path.join("tsf", "library3d.py"),
    os.path.join("templates", "contracts", "story.schema.json"),
    os.path.join("templates", "contracts", "BRIEF_story.md"),
    os.path.join("tools", "validate-3d-library.py"),
    os.path.join("tools", "validate-story.py"),
    os.path.join(".agents", "skills", "tiktok-3d-storyteller", "SKILL.md"),
    os.path.join(".agents", "skills", "blender-component-library", "SKILL.md"),
    os.path.join("docs", "commands", "watch.md"),
    os.path.join("skills", "watch", "SKILL.md"),
    os.path.join("skills", "watch", "scripts", "watch_local.py"),
    os.path.join("tools", "check-3d-acting-and-grounding.py"),
    os.path.join("tools", "validate-acting-map.py"),
    os.path.join("library", "styles", "index.json"),
    os.path.join("tools", "validate-style-choice.py"),
    os.path.join("templates", "contracts", "style-choice.schema.json"),
    os.path.join("templates", "contracts", "BRIEF_style_choice.md"),
    os.path.join("docs", "ESTILOS_3D_E_ANALISE_YOUTUBE.md"),
]

INSTRUCTION_GLOBS_ROOTS = [
    "AGENTS.md",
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
    ("nome exato do produto e texto do botão", "postagem agora usa o link do vídeo de referência, não o nome/botão"),
    ("Sem URLs, sem dados falsos", "o app agora entrega o link do vídeo de referência"),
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
    "reference-blueprint.json",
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
    "analytics/GANCHOS.md",
    "referenceUrl",
    "cesta amarela",
    "--original",
    "Elenco multi-voz",
    "voiceSegments",
    "tS45q0QcrDHqHoaWdCDR",
    "element-map.json",
    "validate-element-map.py",
    "/watch",
    "check-3d-acting-and-grounding.py",
    "style-choice.json",
    "library/styles/index.json",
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


# Desde 25/12/2026: garimpo gratuito de referências obrigatório no repo e banimento permanente de
# bonecos 3D prontos/stock rigados (Grab3D) e do boneco procedural Python antigo em produções novas.
BANNED_ASSET_RE = None
HISTORICAL_ALLOWED = {
    # entregas/registros anteriores ao banimento, mantidos como histórico
    "deliveries/handgrip-100-dias-3d-v1/deliverable.json",
    "deliveries/handgrip-100-dias-3d-v1/timeline.json",
    "analytics/ganchos.json",
}
SCAN_PREFIXES = ("work/", "templates/", "lib/", "library/", "assets/", "deliveries/", "examples/")
SCAN_EXT = (".py", ".json", ".md", ".html", ".js", ".mjs", ".ts", ".txt", ".glb", ".gltf", ".fbx", ".blend")


def _git_changed_files():
    import subprocess
    names = set()
    cmds = [
        ["git", "diff", "--name-only", "--diff-filter=ACMR", "HEAD"],
        ["git", "diff", "--name-only", "--diff-filter=ACMR", "--cached"],
        ["git", "ls-files", "--others", "--exclude-standard"],
    ]
    base = os.environ.get("GUARD_BASE_REF")
    if base:
        cmds.append(["git", "diff", "--name-only", "--diff-filter=ACMR", base + "...HEAD"])
    for cmd in cmds:
        try:
            out = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, timeout=30).stdout
        except Exception:  # noqa: BLE001
            continue
        names.update(x.strip() for x in out.splitlines() if x.strip())
    return names


def check_garimpo_and_banned_assets():
    import json
    import re
    errors = []
    script = os.path.join(REPO, "scripts", "garimpo_videos_ia.py")
    radar = os.path.join(REPO, "config", "radar_perfis_ia.json")
    if not os.path.isfile(script):
        errors.append("scripts/garimpo_videos_ia.py ausente (garimpo gratuito de referências, AGENTS.md 2.3)")
    else:
        try:
            compile(open(script, encoding="utf-8").read(), script, "exec")
        except SyntaxError as exc:
            errors.append("scripts/garimpo_videos_ia.py com erro de sintaxe: %s" % exc)
    if not os.path.isfile(radar):
        errors.append("config/radar_perfis_ia.json ausente (radar de perfis IA, AGENTS.md 2.3)")
    else:
        try:
            data = json.load(open(radar, encoding="utf-8"))
            profiles = data.get("profiles") if isinstance(data, dict) else None
            handles = [(p.get("handle") if isinstance(p, dict) else p) for p in (profiles or [])]
            handles = [str(h).strip().lstrip("@") for h in handles if h]
            if not handles:
                errors.append("config/radar_perfis_ia.json sem perfis")
            bad = [h for h in handles if not re.fullmatch(r"[A-Za-z0-9._]+", h)]
            if bad:
                errors.append("config/radar_perfis_ia.json com handles inválidos: %s" % ", ".join(bad))
        except ValueError as exc:
            errors.append("config/radar_perfis_ia.json inválido: %s" % exc)

    banned = re.compile(r"man-rigged|human-muscles-rigged|grab3d", re.IGNORECASE)
    procedural = re.compile(r"character3d|character_v2\b|add_stylized_diorama_human|DioramaHuman")
    candidates = set(_git_changed_files())
    # work/ é ignorado pelo git, mas é onde as produções novas acontecem.
    # Só olha arquivos mexidos depois que o banimento entrou em vigor (25/12/2026 15:30 BRT),
    # para não reprovar projetos antigos que ficaram no disco.
    import datetime as _dt
    cutoff = _dt.datetime(2026, 12, 25, 15, 30, tzinfo=_dt.timezone(_dt.timedelta(hours=-3))).timestamp()
    work = os.path.join(REPO, "work")
    if os.path.isdir(work):
        for root, _, files in os.walk(work):
            for name in files:
                full = os.path.join(root, name)
                try:
                    if os.path.getmtime(full) >= cutoff:
                        candidates.add(os.path.relpath(full, REPO))
                except OSError:
                    pass
    for rel in sorted(candidates):
        rel_n = rel.replace(chr(92), "/")
        if rel_n in HISTORICAL_ALLOWED or not rel_n.startswith(SCAN_PREFIXES):
            continue
        if not rel_n.endswith(SCAN_EXT):
            continue
        if banned.search(rel_n):
            errors.append("%s: asset/nome proibido de boneco 3D stock (AGENTS.md 2.2)" % rel_n)
            continue
        path = os.path.join(REPO, rel_n)
        if not os.path.isfile(path) or os.path.getsize(path) > 5_000_000:
            continue
        try:
            body = open(path, encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        if banned.search(body):
            errors.append("%s: usa boneco 3D pronto/stock rigado proibido (Grab3D / man-rigged / human-muscles-rigged; AGENTS.md 2.2)" % rel_n)
        if rel_n.endswith(".py") and "/blender/" in "/" + rel_n and not rel_n.startswith("lib/") and procedural.search(body):
            errors.append("%s: usa personagem 3D proibido (character3d/character_v2 ou humano de blocos; AGENTS.md 2.2)" % rel_n)
    return errors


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
    # Desde 25/12/2026 (15:44 BRT, pedido do Arthur): AGENTS.md é o ÚNICO arquivo padrão de regras.
    sys.path.insert(0, os.path.join(REPO, "scripts"))
    from sync_agent_docs import parallel_rule_files  # noqa: E402
    for rel in parallel_rule_files():
        errors.append("%s existe: arquivo paralelo de regras proibido; AGENTS.md é o único padrão (apague-o)" % rel)
    for needle in ("garimpo_videos_ia.py", "radar_perfis_ia.json", "man-rigged.glb", "clay_studio3d"):
        if needle not in agents:
            errors.append("AGENTS.md sem trecho obrigatório: %s" % needle)
    for needle in (
        "historinha original",
        "contracts/story.json",
        "library/3d/registry.json",
        "3 vídeos por dia",
        "farmando aura",
        "validate-3d-library.py",
        "validate-story.py",
        "factory blueprint",
        "narrationPlan",
        "--prefer-format 3d",
        "visual-reference-qa.py",
        "tapete-gelado-cachorro-3d-v1",
        "audioUrl",
        "crave clipes fixos",
        "drop-aura",
        "surprise-reveal",
        "Tipografia cinética",
    ):
        if needle not in agents:
            errors.append("AGENTS.md sem trecho obrigatório de 28/12/2026: %s" % needle)
    if "foco padrão atual de produção é o vídeo 2D" in agents:
        errors.append("AGENTS.md ainda diz que o foco padrão é o 2D (revogado em 28/12/2026)")
    if "Use no mínimo 6 das 8 peças da família" in agents:
        errors.append("AGENTS.md ainda obriga a família 2d-v2-infografico")
    for needle in ("--min-likes 10000", "mais de 10.000 curtidas verificadas", "carrinho laranja do tiktok shop",
                   "referencias-do-dia.json", "garimpo_merge_browser.py", "nunca poste automaticamente"):
        if needle.lower() not in agents.lower():
            errors.append("AGENTS.md sem trecho obrigatório de 31/12/2026: %s" % needle)
    import re
    old_floor = re.compile(r"(?:≥|>=|mínimo(?: de)?|piso(?: de)?)\s*(?:50[.,_ ]?000|50 ?mil|50k)\s*(?:views|visualiza)", re.I)
    for rel in ("AGENTS.md", "docs/commands/2d.md", "docs/commands/3d.md",
                ".agents/skills/tiktok-3d-producer/SKILL.md", ".agents/skills/tiktok-3d-storyteller/SKILL.md",
                "docs/FORMATO_3D_PADRAO.md", "templates/contracts/BRIEF_story.md"):
        body = (_read(rel) or "").replace("*", "")
        if old_floor.search(body):
            errors.append("%s ainda usa o piso antigo de visualizações (substituído em 31/12/2026)" % rel)

    errors.extend(check_garimpo_and_banned_assets())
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
            if "referenceUrl" not in body:
                errors.append("%s sem referenceUrl (link do vídeo de referência, AGENTS.md seção 6)" % rel)
    if "Sem URLs" in agents:
        errors.append("AGENTS.md ainda diz Sem URLs; o app agora entrega o link do vídeo de referência")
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
