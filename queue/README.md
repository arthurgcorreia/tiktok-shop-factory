# Fila compartilhada

`queue.json` (criado no primeiro `factory queue add`) e a trava `.lock` ficam fora do git por padrão.
Com `queue.git_sync: true` (orquestradores em máquinas diferentes) o `queue.json` é versionado a cada add/claim/done.
Comandos e regras de colisão: `docs/GEMINI_ANTIGRAVITY.md`.
