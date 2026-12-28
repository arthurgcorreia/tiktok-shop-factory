# Orquestrador — ponto de entrada

Qualquer IA (Claude, Grok, Gemini/Antigravity, Codex ou outra) começa **aqui**, não na memória do chat. A fonte da verdade é a branch `main` em `github.com/arthurgcorreia/tiktok-shop-factory`. Disco local de outra sessão não conta.

## Ordem obrigatória

1. `git pull --rebase origin main` (ou `git fetch origin` e trabalhar em cima de `origin/main`). Sem isso, a regra que você leu pode estar velha.
2. Leia [AGENTS.md](../AGENTS.md). Formato do vídeo, voz, SFX, hashtag, fila e entrega estão lá. Este diretório não substitui esse arquivo.
3. Siga os scripts que já existem. O CLI é `python factory.py` (no Windows e no Linux). Não invente outro pipeline.
4. Para produzir um vídeo, siga [PIPELINE.md](PIPELINE.md).
5. Para saber o que roda sozinho, leia [SCHEDULES.md](SCHEDULES.md) e o arquivo de máquina [schedules.json](schedules.json).
6. Para mudar uma regra ou um horário, siga [CHANGING-RULES.md](CHANGING-RULES.md).

## Onde cada um trabalha e renderiza

- **Formato:** desde 28/12/2026 o padrão é o **3D**, replicando a referência viral (`factory blueprint`). Garimpo: `--prefer-format 3d`. Vídeo original: `factory 3d --original --slug <slug>`. O 2D (`/2d`) só quando pedido. Sem os bonecos 3D proibidos (`AGENTS.md` › 2.0 e 2.2). Gancho: `analytics/GANCHOS.md`. Edição de alto nível adaptável: `AGENTS.md` › 2.4. Formatos drop/surpresa: `AGENTS.md` › 2.5. Entrega pode levar `audioUrl` opcional.
- **Render 3D:** 1º RunPod GPU econômica (padrão do `factory render` desde 18/12/2026; desde 23/12/2026 fila RTX 3070 → A5000 → A4000 → 3080 / 3080 Ti / A4500 / 4070 Ti / 4000 Ada, Community Cloud primeiro pelo menor preço, depois Secure Cloud; fallback automático só 3090/3090 Ti, nunca GPUs caras como 4090); 2º Blender local-cpu na nuvem do Grok Bot, só como fallback (sem RUNPOD_API_KEY ou se o RunPod falhar). Sempre 720x1280, 6 amostras, OIDN, `--existing skip`.
- **Antigravity:** faz todo o trabalho, render incluso, exclusivamente na nuvem dele. Nunca no PC do Arthur, nunca no RunPod.

## O que não fazer

- Não postar no TikTok.
- Não fazer deploy do app nem editar o código do app. O Grok publica `deliveries/` sozinho.
- Não gravar segredo em arquivo do git (`.env`, token, chave). `python scripts/secret_scan.py` antes do commit.
- Não tratar chat antigo como regra. Se não está na `main`, não existe.
