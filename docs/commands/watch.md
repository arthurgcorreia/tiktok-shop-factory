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
3. **Atuação natural, contida e fiel ao `acting-map.json` (zero convulsão, zero pulso torcido, zero olho virado):** quem fala gesticula apenas nas ênfases e volta ao repouso (holds são naturais)? Quem escuta fica calmo com braços em repouso e reações sutis motivadas (sem agitação ou convulsão)? Zero pulsos torcidos/dobrados para trás, zero olhos virados mostrando só o branco, zero mãos atravessando o corpo, zero pés afundados no chão? Lip-sync com visemas distintos (sem "ba ba ba")? Qualquer falha = REPROVADO.
4. **Beleza e distinção dos personagens:** os personagens são visualmente atraentes, expressivos e claramente distintos entre si?
5. **Produto 100% fiel (fotos oficiais originais no 3D):** o produto aparece com nitidez usando exclusivamente fotos oficiais originais do anúncio (zero vídeo de terceiro no 3D, zero modelagem 3D do produto)?
6. **Áudio limpo (zero corte de palavra, zero risada forçada) + legendas + cenário limpo:** nenhuma palavra/sílaba cortada ou colada sem pausa natural? Zero risadas forçadas do ElevenLabs? Zero partículas brancas sem contexto em ambientes internos? Transcrição bate com legendas brancas com contorno preto e sem sobreposição em rostos?
7. **Veredito explícito:** `VEREDITO: APROVADO` ou `VEREDITO: REPROVADO` (se reprovado, corrigir e re-renderizar antes de entregar).

8. **Metadados de postagem:** confirme que `card.json` preserva `referenceUrl` válido do TikTok e legenda limpa.

## 3D sem humanos atuando (desde 30/12/2026, 14:40 BRT)
Nos vídeos 3D novos, a história é contada por animais estilizados, objetos/mascotes expressivos ou cenas explicativas. Na revisão, além dos itens acima:
9. **Sem humanos atuando:** nenhum humano protagonista (Rocketbox, Snow/Rain, humano procedural ou de blocos) aparece. Se aparecer = REPROVADO.
10. **Movimento fluido e com propósito dos sujeitos não humanos:** câmera viva, física crível, *squash and stretch* agradável, rigs simples sem rigidez; nada de tremor/jitter, nada de movimento constante, nada de sujeito congelado; quem não está "falando" reage de leve. Boca simples acompanha a fala sem "ba ba ba".
11. **Fidelidade ao mapa de movimento v2.0:** as ações planejadas em `contracts/acting-map.json` aparecem na tela nos tempos certos.
12. Compare a qualidade técnica geral (modelagem, materiais, luz, câmera, acabamento) com o benchmark https://www.instagram.com/reel/DhahZh3h7YT/.
