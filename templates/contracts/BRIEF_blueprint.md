# Brief: análise cena a cena da referência (reference-blueprint.json)

Antes de research, roteiro ou cena, assista o vídeo de referência inteiro. Use `analysis/contact_*.jpg`, `analysis/cuts.json`, `analysis/transcript.json` e `analysis/analysis.json`.

O nosso vídeo **replica a construção do original**:
- gancho (visual + fala dos 2 primeiros segundos)
- estilo visual
- design dos personagens
- cenários
- paleta
- enquadramentos
- câmera
- cortes
- transições
- legendas
- estrutura narrativa
- vozes (1, 2 ou 3)
- som (música e SFX)

Padronize só o processo técnico e a qualidade (1080x1920, 30 fps, produto em foto original real, QA). Não reutilize o personagem, o cenário nem a composição de um vídeo nosso anterior.

Preencha cada campo com o que a referência faz, cena a cena em `scenes[]`. Troque `status` para `ready` e rode `factory blueprint <slug>`.

Vídeo original sem referência: descreva a construção escolhida a partir de um viral do mesmo produto (o `referenceUrl` continua obrigatório na entrega).
