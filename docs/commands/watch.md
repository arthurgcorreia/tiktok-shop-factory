# /watch — Revisão crítica assistindo o vídeo inteiro (obrigatório antes de entregar)

Skill vendored de `bradautomates/claude-video` (MIT, em `skills/watch/`) adaptada para arquivos locais no Linux (`ffmpeg` + `faster-whisper` local, sem precisar de chave de API).

## Quando usar
- **OBRIGATÓRIO** como último passo de QA antes de commitar ou publicar qualquer entrega em `deliveries/<slug>/` (tanto `/3d` quanto `/2d`).
- Também pode ser chamado manualmente com `/watch <caminho-do-video.mp4>`.

## Como executar
```bash
python3 skills/watch/scripts/watch_local.py work/<slug>/app/video-web.mp4 --out-dir work/<slug>/qa/watch --fps 0.6 --lang pt
```

Em seguida:
1. Leia `work/<slug>/qa/watch/watch-timeline.md`.
2. **Abra e inspecione visualmente** `work/<slug>/qa/watch/watch-contact-sheet.jpg` e os frames individuais em `work/<slug>/qa/watch/frames/` (principalmente gancho 0–3 s, transições, planos de diálogo, reveal do produto e fechamento).
3. Escreva a revisão crítica honesta em `deliveries/<slug>/qa/watch-review.md` (também copiada em `work/<slug>/qa/watch-review.md`) respondendo explicitamente a todos os itens do checklist abaixo.

## Checklist crítico obrigatório (`qa/watch-review.md`)
1. **História e sentido geral:** a narrativa prende nos primeiros 2 s, faz sentido do começo ao fim, tem personalidade e entrega um payoff engraçado?
2. **Zero flutuação / grounding:** todos os personagens mantêm contato real com cama, chão ou assento em todos os segundos? (Qualquer flutuação = REPROVADO.)
3. **Atuação de corpo inteiro (zero boneco parado):** os personagens gesticulam com braços, cabeça, tronco, sobrancelhas, olhos e reagem quando o outro fala? Se parecer só lip-sync = REPROVADO.
4. **Beleza e distinção dos personagens:** os personagens são visualmente atraentes, expressivos e claramente distintos entre si?
5. **Produto 100% fiel (fotos oficiais originais no 3D):** o produto aparece com nitidez usando exclusivamente fotos oficiais originais do anúncio (zero vídeo de terceiro no 3D, zero modelagem 3D do produto)?
6. **Sincronia áudio + legendas + SFX:** transcrição bate com legendas brancas com contorno preto? Corte e ritmo limpos? Sem sobreposição de texto em rostos?
7. **Veredito explícito:** `VEREDITO: APROVADO` ou `VEREDITO: REPROVADO` (se reprovado, corrigir e re-renderizar antes de entregar).

8. **Metadados de postagem:** confirme que `card.json` preserva `referenceUrl` válido do TikTok e legenda limpa.
