# Como contribuir

## Regra rígida de versionamento
1. **Toda implementação nova só está entregue quando está no GitHub**: commit com mensagem descritiva em pt-BR + `git push origin main`. Trabalho que ficou só local não conta.
2. Mensagem de commit: primeira linha curta no imperativo dizendo **o quê** (ex.: `render: retoma blocos parciais no backend local-gpu`); corpo dizendo **por quê** e como testar.
3. Um commit por mudança lógica. Nada de "update", "fix" ou "wip" soltos.
4. Antes de commitar, rode:
   ```bash
   python -m unittest discover -s tests
   python -m unittest discover -s runpod/tests
   python scripts/secret_scan.py          # falha se achar chave/token
   python scripts/sync_agent_docs.py --check
   python scripts/run-guards.py           # paridade, entregas, orquestrador
   git config core.hooksPath .githooks    # ou bash scripts/install-hooks.sh
   ```
5. Nunca commitar: `.env`, chaves (ElevenLabs, RunPod, Vercel, TikTok), `work/`, `.venv/`, `.tools/`, frames, vídeos baixados ou renders. O `.gitignore` já cobre; não force (`git add -f`) nada disso.
6. Regras de produto/estilo mudaram? Edite **só** o `AGENTS.md`, o único arquivo padrão de regras (desde 25/12/2026 não existem mais `CLAUDE.md`, `GEMINI.md` nem cópia em `.cursor/rules/`; o guard bloqueia a volta deles). `python scripts/sync_agent_docs.py` só espelha os comandos em `.claude/commands/`.
7. Vídeo novo aprovado que vira referência: copie para `examples/<slug>/` só os arquivos pequenos (script de cenas, `timeline.json`, `deliverable.json`, `audio/sfx_timeline.json`, transcrição, `research/sources.txt`). Nunca frames ou mp4.

## Fluxo de branch e worktree
- `origin/main` é a verdade. O Antigravity lê o GitHub, não o checkout local de outro agente. Sem `git push origin main`, a mudança não existe.
- Ninguém edita o checkout principal. Cada tarefa abre um worktree (regra em `AGENTS.md` › 0.1):

  ```bash
  git fetch origin
  git worktree add .worktrees/<papel>-<assunto> -b agente/<papel>/<assunto> origin/main
  ```

- O agente commita e dá push da branch `agente/<papel>/<assunto>`. O orquestrador confere, faz merge na `main` e `git push origin main`. Depois: `git worktree remove .worktrees/<papel>-<assunto>`.
- Dois orquestradores ao mesmo tempo (Grok Bot e Gemini): worktrees diferentes e `work/<slug>` diferente (item pego pela fila). Nunca commitar `work/`.
