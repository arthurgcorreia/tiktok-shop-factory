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

- **Formato:** 3D do Blender é o padrão (`/3d` ou `factory run`). Vídeo original, sem referência: `factory 3d --original --slug <slug>`. O 2D da `library/` é opção secundária, só com `/2d` ou `--format 2d` ([AGENTS.md](../AGENTS.md) seção 10). Gancho: `analytics/GANCHOS.md`.
- **Render 3D:** 1º RunPod RTX A5000 (padrão do `factory render` desde 18/12/2026; community, depois secure; sem vaga, A4000 e outras OptiX mais baratas); 2º Blender local-cpu na nuvem do Grok Bot, só como fallback (sem RUNPOD_API_KEY ou se o RunPod falhar). Sempre 720x1280, 6 amostras, OIDN, `--existing skip`.
- **Antigravity:** faz todo o trabalho, render incluso, exclusivamente na nuvem dele. Nunca no PC do Arthur, nunca no RunPod.

## O que não fazer

- Não postar no TikTok.
- Não fazer deploy do app nem editar o código do app. O Grok publica `deliveries/` sozinho.
- Não gravar segredo em arquivo do git (`.env`, token, chave). `python scripts/secret_scan.py` antes do commit.
- Não tratar chat antigo como regra. Se não está na `main`, não existe.
