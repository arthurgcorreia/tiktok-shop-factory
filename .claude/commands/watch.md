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

## 3D com bonequinhos simples de massinha (desde 30/12/2026, 15:21 BRT)
Nos vídeos 3D novos, o elenco padrão são os bonequinhos simples de massinha (`char_clay_bonequinho_v1`), como nos vídeos que mais deram certo. Na revisão, além dos itens acima:
9. **Elenco certo:** os personagens são os bonequinhos simples, lisos e arredondados de massinha (ou animais, objetos, mascotes e cenas explicativas como complemento). Snow/Rain, Rocketbox, stock rigados, `character_v2`, humanos de blocos ou os humanos reprovados do lençol v1 = REPROVADO.
10. **Movimento simples, suave e com propósito:** bonequinhos com movimentos suaves e com easing, sem tremor, sem rigidez estranha, sem movimento constante; ninguém congelado o plano inteiro. Lip-sync não é exigido; a boca simples pode mudar de expressão.
11. **Ritmo e explicação:** narração conduzindo, planos curtos alternando o bonequinho com closes 3D explicativos, história original com gancho forte.
12. **Fidelidade ao mapa de atuação v2.0** e qualidade técnica geral comparada ao benchmark https://www.instagram.com/reel/DhahZh3h7YT/.
13. **Visual fiel aos originais:** bonequinhos com a mesma massinha limpa, colorida e macia, cenário colorido e luz macia dos vídeos `corda-pular-3d-v1` e Kokeshi. Não reprove esses bonequinhos por não terem textura realista. Confira frente e 3/4: braço acenando para fora, sem atravessar a cabeça; cabelo e barba sem cobrir os olhos ou a boca.
14. **Câmera sempre viva (regra permanente desde 01/01/2027, 16:00 BRT — nunca parada/travada):** confira plano por plano que o efeito de câmera planejado em `acting-map.json` (`beats[].camera`) acontece de verdade na tela (push-in, zoom punch na batida, foco no personagem específico que fala/reage, pan/truck, órbita sutil, dolly-out reveal, drift orgânico contido). Qualquer plano com câmera completamente parada/travada OU com tremor constante enjoativo = **REPROVADO**.

15. Sem animação ou câmera repetida (desde 01/01/2027, 22:42 BRT, AGENTS.md seção 2.0.7): confira se algum clipe de movimento recomeça ou se repete de forma visível no mesmo personagem, e se o mesmo efeito de câmera volta em planos consecutivos ou próximos, ou domina o vídeo (por exemplo o mesmo zoom no personagem e depois nas bactérias). Qualquer um desses casos = REPROVADO.
16. CTA gritada por um personagem (desde 01/01/2027, 22:42 BRT, AGENTS.md seção 2.0.7): a chamada final precisa ser um personagem gritando, mais alto, assustado ou desesperado, com atuação correspondente. CTA calma de narrador = REPROVADO. Continua proibida risada.
17. **Animação esquelética real em todo ser vivo (Regra 2.0.8):** confirme que bonequinhos, cachorros e qualquer animal/criatura se movem de forma fluida via `ARMATURE`/`pose.bones` (coluna, pescoço, cabeça, membros, cauda/orelhas, boca/língua) com follow-through, sem rigidez robótica nem movimento só de bloco rígido. Animação robótica ou sem esqueleto em ser vivo = **REPROVADO**.
18. **Tudo que a narração diz aparece na tela (Regra 2.0.8):** compare frase a frase da transcrição com os quadros extraídos. Toda ação, sintoma, objeto ou situação citada na narração (ex.: cachorro lambendo a pata, barriga vermelha, gominha, comemoração) precisa estar claramente visível no plano correspondente. Ação narrada que não aparece na imagem = **REPROVADO**.
