# Como mudar uma regra ou um horário

A `main` é a única fonte. Chat não muda regra. Uma IA altera arquivo, valida, abre PR e só considera feito depois do merge na `main`.

## Regra de vídeo ou de processo

1. `git pull --rebase origin main`.
2. Branch nova. Não edite a `main` no meio do trabalho de outro agente. Papel `regras`: worktree `.worktrees/regras-<assunto>`, branch `agente/regras/<assunto>` ([AGENTS.md](../AGENTS.md) seção 0.1).
3. Edite `AGENTS.md`. `AGENTS.md` é o único arquivo padrão de regras (desde 25/12/2026); não recrie `CLAUDE.md`, `GEMINI.md` nem cópias. `python scripts/sync_agent_docs.py` só espelha os comandos em `.claude/commands/` e falha se um arquivo paralelo de regras existir.
4. Se a mudança afeta produção, atualize o doc citado (`docs/FORMATO_3D_PADRAO.md`, `docs/PRE_RENDER_CHECKLIST.md`, `docs/SFX_STANDARD.md`) em vez de inventar um segundo manual.
5. `python -m unittest discover -s tests` e `python -m unittest discover -s runpod/tests`.
6. `python scripts/secret_scan.py`.
7. Abra o PR para a `main`. Não faça push direto na `main` no lugar do PR, salvo ordem explícita de integrar depois da conferência.

## Tarefa agendada

1. Crie ou edite `.github/workflows/<nome>.yml` com o `cron` em UTC e, se for manual também, `workflow_dispatch`.
2. Atualize `orchestrator/schedules.json` (o `cron` tem que ser o mesmo texto do workflow) e `orchestrator/SCHEDULES.md` (dono, gatilho, o que faz, onde grava, comando manual).
3. Rode `python tools/check-orchestrator.py`. O workflow de PR `.github/workflows/orchestrator-check.yml` roda o mesmo script.
4. Não coloque valor de secret no YAML. Use `${{ secrets.NOME }}`. Nomeie o secret no markdown; o valor fica no GitHub e no ambiente.
5. O job tem que sair 0 quando o secret ainda não existe, se a falta de credencial for um estado esperado (como o insights diário). Não abra issue spam por isso.

## Proibido neste fluxo

- Postar no TikTok.
- Gravar token, chave ou `.env` no commit.
- Mudar o app ou fazer deploy.
- Inventar um comando que o `factory` não tem. Se precisar de comando novo, ele entra no CLI com teste, no mesmo PR.
