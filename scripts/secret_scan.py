#!/usr/bin/env python3
"""Procura segredos nos arquivos que iriam para o git (rastreados + não ignorados). Sai com 1 se achar algo.
Uso: python scripts/secret_scan.py [--all-files]"""
import os, re, subprocess, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATTERNS = {
    "ElevenLabs key": r"\bsk_[a-f0-9]{40,}\b",
    "RunPod key": r"\brpa_[A-Za-z0-9]{20,}\b",
    "Vercel token": r"\b(vercel_[A-Za-z0-9]{20,}|vc[pk]_[A-Za-z0-9]{20,})\b",
    "GitHub token": r"\b(gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})\b",
    "OpenAI/Anthropic key": r"\b(sk-(proj-|ant-)?[A-Za-z0-9_\-]{30,})\b",
    "Google API key": r"\bAIza[0-9A-Za-z_\-]{35}\b",
    "AWS key": r"\bAKIA[0-9A-Z]{16}\b",
    "Slack token": r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b",
    "chave privada": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "atribuição com segredo": r"(?i)\b(ELEVENLABS_API_KEY|RUNPOD_API_KEY|VERCEL_TOKEN|XI_API_KEY|FACTORY_QUEUE_TOKEN|GH_FACTORY_TOKEN|TIKTOK_CLIENT_SECRET|TIKTOK_REFRESH_TOKEN|API_KEY|SECRET|TOKEN)[ \t]*[=:][ \t]*['\"]?[A-Za-z0-9_\-]{16,}",
}
# Placeholders públicos de documentação (ex.: AKIAIOSFODNN7EXAMPLE é o exemplo oficial da AWS).
ALLOW = [r"test-key", r"sk_live_example", r"CstacWqMhJQlnfLPxRG4", r"^AKIAIOSFODNN7EXAMPLE$", r"^rpa_(EXAMPLEONLY)+$"]


def files(all_files):
    if all_files:
        for root, dirs, fs in os.walk(REPO):
            dirs[:] = [d for d in dirs if d not in (".git", ".venv", ".tools", "node_modules", "work")]
            for f in fs: yield os.path.relpath(os.path.join(root, f), REPO)
        return
    out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=REPO, capture_output=True, text=True).stdout
    yield from (l for l in out.splitlines() if l)


def main():
    hits = []
    for rel in files("--all-files" in sys.argv):
        p = os.path.join(REPO, rel)
        try:
            if os.path.getsize(p) > 5_000_000: continue
            txt = open(p, encoding="utf-8", errors="ignore").read()
        except (OSError, IsADirectoryError):
            continue
        for name, pat in PATTERNS.items():
            for m in re.finditer(pat, txt):
                s = m.group(0)
                if any(re.search(a, s) for a in ALLOW): continue
                line = txt.count("\n", 0, m.start()) + 1
                hits.append("%s:%d  %s  (%s…)" % (rel, line, name, s[:12]))
    for h in hits: print("SEGREDO? " + h)
    print("varredura: %s" % ("LIMPO" if not hits else "%d achado(s)" % len(hits)))
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
