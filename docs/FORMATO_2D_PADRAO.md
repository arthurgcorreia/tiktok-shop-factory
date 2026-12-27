# FORMATO 2D PADRÃO — "2D v2 infográfico" (obrigatório no modo 2D desde 17/12/2026)

Desde 25/12/2026 (15:42 BRT, pedido do Arthur) o **2D HyperFrames é o foco padrão atual de produção**, em qualidade máxima. Este documento vale para todo vídeo 2D.
> **Desde 25/12/2026 (15:42 BRT, pedido do Arthur): o 2D HyperFrames é o foco padrão atual de produção, em qualidade máxima** (cenas ricas e animadas no nível de retenção de `ZSGHyBnoP`, zero poluição visual, produto exclusivamente em foto original real, voz Will `eleven_v4`, SFX v3 denso, capa dedicada, zero duplo sentido). Ver `AGENTS.md` › 2.0. Referências novas vêm do garimpo gratuito `python3 scripts/garimpo_videos_ia.py --out-dir /workspace/garimpo-ia --max-videos 20` (`AGENTS.md` › 2.3).


## Por que mudou
Pedido do Arthur em 17/12/2026: os vídeos 2D estavam "muito simples, com imagens nada a ver, nada que retenha a atenção". O 2D tem que ter a mesma **densidade de ELEMENTOS NA TELA** que o 3D.
Referência: @achadinhostikkot, hand grip, 64 s, cerca de 3,6 mi views (`https://vt.tiktok.com/ZSGHyBnoP/`, vídeo 7717913526580317460). O primeiro vídeo neste padrão é `deliveries/hand-grip-2d-v1/` (projeto `work/hand-grip-2d-v1/`, que não vai pro git).

## O que a referência faz (e o 2D agora copia)
- Fundo escuro com **grade e raios**, cantoneiras e brilhos; nunca fundo liso vazio.
- **Medalhão de capítulo** no topo de cada cena ("DIA 15 · MÚSCULOS ATIVOS") e um subtítulo em pílula.
- **Tela dividida antes/depois** com VS: "DIA 01 · 5 KG" contra "DIA 100 · 40 KG", com contador subindo.
- **Linha do tempo de dias** com marcos acendendo um a um.
- **Raio-x do mecanismo** (da anatomia, nunca do produto): antebraço em corte, fibras e tendões pulsando, brilho na área que trabalha e rótulos com linha guia.
- **Medidor (gauge)** com ponteiro subindo de FRACA para FORTE, com texto qualitativo.
- **Comparação de objetos do dia a dia** (sacola pesada, pote emperrado) com etiqueta e ação (levantar ou abrir).
- **Personagem de corpo inteiro** (pernas, bermuda e tênis) segurando o objeto na mão, com poses (flex, braços para cima) e badges.
- **Produto real recortado** com régua de carga vertical e selos um por vez; no fim, **pedestal + botão + seta curva até o carrinho + pergunta**.
- Troca visual a cada 2–3 s; dentro de cada cena sempre há algo se mexendo (contador, brilho, pulso, ponteiro).

## Peças obrigatórias (família `2d-v2-infografico` em `library/pieces/`)
| Peça | Uso | Parâmetros principais |
|---|---|---|
| `split-vs` | gancho/antes-depois | `L_LABEL/L_VALUE/R_LABEL/R_VALUE`, `CHAR_L/CHAR_R`, `HOLD_L/HOLD_R` (objeto na mão), `COUNT_FROM/TO` com `COUNT_EL` (`label` conta os dias na pílula; `value` conta a carga embaixo e a pílula fica fixa, ex. "DIA 100" com 5→40 KG, `COUNT_PREFIX: ""`, `COUNT_SUFFIX: " KG"`), `SQ` (apertos) |
| `day-timeline` | promessa do desafio ("100 DIAS") | `TITLE`, `DAYS`, `LIT`, `STEP` |
| `hero-scene` | personagem vivendo a dor ou o resultado | `CHAR`, `POSE` (flex/up), `HOLD`, `ITEM_L/ITEM_R`, `BAR_*`, `BADGE*`, `CNT_*` |
| `xray-mechanism` | mecanismo por dentro da anatomia/efeito/fenômeno, nunca do produto (e mito/jeito errado em vermelho); se mostrar o produto, use o recorte da foto original | `PROP`, `FRAME` none/circle, `FIBER`, `GLOW`, `LABELS`, `BAR_*`, `BOTTOM` |
| `gauge-meter` | evolução qualitativa | `FROM/TO`, `LOW/HIGH`, `LABEL` |
| `compare-items` | ganho na vida real | `ITEM1..3`, `TAG`, `ACTION` lift/open |
| `product-scale` | produto real em 65–85% | `PHOTO` (recorte real), `S_MIN/S_MAX`, `UNIT`, `F1..F3`, `SOLD` |
| `cta-pedestal` | fechamento | recorte da foto original real do produto no pedestal, botão `<PRODUTO> AQUI`, seta curva ao carrinho, `QUESTION` |

Peças antigas (`hook-closeup`, `mechanism-cutaway`, `myth-wrong`, `product-reveal`, `cart-cta`, `transition-swipe`, `character`, `captions`) continuam válidas, mas um vídeo 2D novo deve usar **no mínimo 6 das 8 peças acima**.

Peças compartilhadas: `library/shared/stage.{css,html,js}` (fundo, grade, raios, cantoneiras, brilhos, medalhão, `counterTo`, `glowAt`, `holdPose`) e `library/shared/character.{svg,js}` (agora com pernas, pose `flex` e mão que segura objeto). Props SVG em `library/props/` (handgrip, forearm-xray, barbell, bag, jar, tv, laptop). Prop novo de **contexto** entra lá, desenhado em SVG por código (nada gerado por IA). **Prop SVG nunca representa o produto do vídeo** (desde 24/12/2026): o produto aparece só pelo recorte da foto original real.

## Produto real: PROIBIDO recriar ou modelar o produto em código (obrigatório desde 24/12/2026, 08:42 BRT, pedido do Arthur)
- **PROIBIDO recriar ou modelar o produto em código** em 2D (SVG, HTML, CSS, Canvas, peças da `library/`, HyperFrames).
- **PROIBIDO inventar ou mostrar peças/mecanismos internos do produto que não existem no produto original.** Motivo real: o Arthur tomou uma restrição no TikTok por representação enganosa depois que um vídeo recriou um irrigador bucal e mostrou partes internas inexistentes no produto original.
- **Sempre que falar do produto ou mostrá-lo em tela**, inclusive na capa (`cover.jpg`), **use APENAS as imagens/fotos originais reais do produto** (recorte de `assets/cutout/`).
- Pode ilustrar em 2D o que **não** é o produto: personagem, anatomia humana (dente, coluna, pele, fibra muscular), objetos do dia a dia de contexto, metáforas visuais, cenários e gráficos.
- Regra completa: `AGENTS.md` › 2.1.
Include em peça: `/*@include stage.css*/`, `<!--@include stage.html-->`, `//@include stage.js`. Mudou algo em `library/shared/`? Rode `python tools/validate-pieces.py` em TODAS as peças, porque o hash de cada uma inclui os compartilhados.

## Regras de montagem (`contracts/scenes2d.json`)
1. **Uma peça por shot** do `timeline.json`, trocando a cada 2–3 s. Uma ideia longa vira duas cenas da mesma peça, e a segunda leva `"CONT": true`: ela começa já montada, sem medalhão nem VS piscando de novo, e não deixa tela vazia no corte.
2. **Nada de quadro vazio entre cenas**: a entrada começa com opacidade de 0,35 a 0,45. Revise os cortes com 4 quadros cada (-1, 0, +1, +2).
3. **Personagem de corpo inteiro** sempre que aparecer e, quando o assunto é o produto ou o exercício, **segurando o objeto** (`HOLD`), nunca com o objeto flutuando na frente do corpo. Se o objeto na mão for o próprio produto, `HOLD` usa o recorte da foto original real, nunca um desenho dele.
4. **Produto**: só o recorte da FOTO REAL (`assets/cutout/*.png`) sempre que o produto aparecer (inclusive antes do reveal, na mão do personagem e na capa); o reveal fica entre 65% e 85% do vídeo, e presente sem buraco até o fim (`product-scale` → `cta-pedestal`, com `CONT` entre as cenas).
5. **Números**: só número real e com fonte. Se a referência promete "+37%" ou "+85% de força", troque por texto qualitativo ("MAIS FORÇA") no `gauge-meter`. Sem número real de vendas, `socialProofUnavailable: true` e nada de "+X vendidos".
6. **Legendas**: 1–2 palavras, quebram em pontuação (inclusive vírgula). Palavras-chave em amarelo via `script.captionHighlights`. Mantenha termos juntos com `captionFixes` (`{"hand":"hand grip","grip":""}`: valor vazio apaga a palavra).
7. **SFX**: cada peça declara seus eventos no `manifest.json` (`t`, `if` aceita lista, `count`/`every` para trens de apertos, contadores e marcos). Ajustes finos em `contracts/sfx_adjust.json`. Squish e contador falando por cima da voz: comece em -16 dB, porque o squeak mascara a fala e derruba o WER do audio-qa.
8. **Rótulos do antes/depois**: os dois lados nunca dizem o mesmo dia. Esquerda "DIA 01", direita "DIA 100" (ou o dia final do desafio), fixos; o que sobe é o valor embaixo.
9. **audio-qa PASSA no master e no web** (`app/video-web.mp4`) antes de copiar para `deliveries/`.

## Gancho e roteiro (iguais ao 3D)
Gancho (desde 18/12/2026): siga o padrão do que já deu certo (o vídeo que viralizou, `corda-pular-3d-v1`, é informativo e de curiosidade) e a referência do vídeo; quanto menos parecer anúncio, melhor; sem frase fixa. A regra antiga de ferida emocional em 2ª pessoa foi revogada. Depois do gancho vem a estrutura da referência (desafio de dias, mecanismo, resultado, produto, CTA), sem promessa milagrosa. Shots com `kind` hook/mechanism/satisfying/myth/wrong/product/cta. Voz Will `eleven_v4` (se houver mais de 1 personagem falando, use `voiceSegments` com vozes secundárias curadas de `factory voices`; guia manual via `factory voice <slug> --guide`), 45–60 s, 120–175 palavras.

## Qualidade transferível do 3D v3 (desde 27/12/2026)
O 2D continua o formato padrão, inclusive na rotina noturna. Do vídeo 3D aprovado entram só estes princípios: produto exclusivamente em foto original real; personagem com acting contínuo; cenário com profundidade (nada de fundo chapado); legendas legíveis com destaque amarelo; capa dedicada com título fora do rosto; QA visual shot a shot; encode 1080x1920 a 30 fps.

## Revisão obrigatória antes de entregar
- Folha a cada 0,5 s do vídeo inteiro; folha dos cortes (4 quadros por corte); folha do trecho do produto até o fim. Salve em `work/<slug>/qa/review/`.
- Confira: personagem com braços e pernas, objeto na mão, nenhum corte vazio, produto contínuo do reveal até o fim, recorte real (não desenho) em toda aparição do produto e na capa, nenhuma parte interna inventada do produto, legenda legível.

## Comandos /2d e /3d
Desde 19/12/2026 os comandos universais existem:
- `/3d` → `python factory.py 3d <link>` (Blender, só se o Arthur pedir 3D)
- `/2d` → `python factory.py 2d <link>` (padrão atual desde 25/12/2026; equivale a `--format 2d`)
Textos: `docs/commands/3d.md`, `docs/commands/2d.md` e `.claude/commands/`. Sem poluição visual: ativos criados e animados.
