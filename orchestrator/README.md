# Orquestrador — ponto de entrada

Qualquer IA (Claude, Grok, Gemini/Antigravity, Codex ou outra) começa **aqui**, não na memória do chat. A fonte da verdade é a branch `main` em `github.com/arthurgcorreia/tiktok-shop-factory`. Disco local de outra sessão não conta.

## Ordem obrigatória

1. `git pull --rebase origin main` (ou `git fetch origin` e trabalhar em cima de `origin/main`). Sem isso, a regra que você leu pode estar velha.
2. Leia [AGENTS.md](../AGENTS.md). Formato do vídeo, voz, SFX, hashtag, fila e entrega estão lá. Este diretório não substitui esse arquivo.
3. Siga os scripts que já existem. O CLI é `python factory.py` (no Windows e no Linux). Não invente outro pipeline.
4. Para produzir um vídeo, siga [PIPELINE.md](PIPELINE.md).
5. Para saber o que roda sozinho, leia [SCHEDULES.md](SCHEDULES.md) e o arquivo de máquina [schedules.json](schedules.json).
6. Para mudar uma regra ou um horário, siga [CHANGING-RULES.md](CHANGING-RULES.md).

## O que não fazer

- Não postar no TikTok.
- Não fazer deploy do app nem editar o código do app. O Grok publica `deliveries/` sozinho.
- Não gravar segredo em arquivo do git (`.env`, token, chave). `python scripts/secret_scan.py` antes do commit.
- Não tratar chat antigo como regra. Se não está na `main`, não existe.
