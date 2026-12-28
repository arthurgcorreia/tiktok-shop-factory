# FORMATO 3D PADRÃO (obrigatório desde 14/12/2026)

> **Desde 28/12/2026 o padrão de produção é o 3D**, replicando a referência viral (`AGENTS.md` › 2.0). **Banimento permanente:** proibido usar bonecos 3D prontos/stock rigados (Grab3D `man-rigged.glb`, `human-muscles-rigged.glb`) e proibido o boneco procedural Python antigo (`lib/blender/character3d.py`, `person`/`character_v2`). Ver `AGENTS.md` › 2.2.

Cada vídeo 3D replica a construção da referência escolhida (`factory blueprint`). A tabela abaixo é histórico do explicador 3D; **não** é um molde visual obrigatório. `tapete-gelado-cachorro-3d-v1` vale como qualidade técnica.
Referência viral histórica: @dicasdaloli, adesivo de espinha, em `examples/ref-analyses/ref1-ANALISE.md`.

## Por que funciona
Mostra o INVISÍVEL (o mecanismo por dentro, em corte, na anatomia, no efeito ou no fenômeno — nunca dentro do produto, ver "Produto real" abaixo), dá satisfação visual, abre prendendo a atenção nos 2 primeiros segundos (no padrão do que já deu certo e da referência), derruba um mito, compara com o jeito errado, troca de visual a cada 2–3 s e só mostra o produto real no fim, com prova social. A abertura não pode parecer aula de anúncio.

## Estrutura (45–60 s; % do tempo)
| % | Beat | O que aparece |
|---|---|---|
| 0–4% (0–2 s) | Gancho | abertura que prende nos 2 primeiros segundos. Desde 18/12/2026: siga o padrão do que já deu certo (o vídeo que viralizou, `corda-pular-3d-v1`, é informativo e de curiosidade) e a referência do vídeo; quanto menos parecer anúncio, melhor; sem frase fixa. A regra de 16/12/2026 (ferida emocional, "Eu sei que, quando você se olha no espelho, …", 2ª pessoa) e a proibição de "Como funciona...?" foram revogadas: o vídeo que viralizou abre com "Como funciona uma corda de pular com rolamento?". Consulte `analytics/GANCHOS.md` para não repetir ganchos já usados. Ding de lâmpada no impacto da cena. Retenção real (16/12/2026, observação, não fórmula): o primeiro frame com o objeto da pessoa segurou melhor (bolinha no tecido, 70% em 1 s), não a lente do aparelho nem um "kit" (36%). Ver `analytics/LEARNINGS.md`. |
| 4–11% | Personagem | o boneco identificável vivendo a dor exata do espectador ("é eu!") |
| 4–17% | Problema por dentro | de onde vem o problema (ex.: fibras virando bolinha) em corte transversal |
| 17–38% | Mecanismo | o mecanismo agindo em CORTE TRANSVERSAL na anatomia, no efeito ou no fenômeno (ex.: dente/gengiva, coluna, fibra do tecido), **nunca** o produto modelado em 3D nem peças internas inventadas do produto; se o produto aparecer aqui, só pela foto original real; resultado satisfatório |
| 38–52% | Mito | "X estraga/dói/…?" → "Não!" + explicação visual (ícone riscado / check) |
| 52–62% | Jeito errado | comparar com o que as pessoas fazem (dedo, gilete, espremer…) e por que piora (tom vermelho) |
| 62–73% | Dica de uso | "Só um detalhe:" melhor jeito/momento de usar |
| 73–80% | PRODUTO REAL | recorte de FOTO REAL do anúncio (sem textos/selos) composto no cenário 3D, entra só aqui; se o produto precisar aparecer antes, também só pela foto original real |
| 80–88% | Como usar | passo a passo rápido (vista de cima) com o produto sempre pela foto original real; personagem, mãos e cenário podem ser 3D |
| 88–92% | Prova social | selo "+X mil vendidos" |
| 92–100% | CTA | "tá baratinho, toca em <PRODUTO> aqui embaixo" + seta animada pro canto inferior esquerdo + pílula "<PRODUTO> AQUI" + pergunta pra comentar |

## Personagem identificável (obrigatório desde 14/12/2026, pedido do Arthur)
Referência: @ashleyzinhaxz "o que acontece se você usar hand grip por 30 dias" (3,1 mi views, 44,5 mil likes, 6,2 mil saves; `factory analyze https://vt.tiktok.com/ZSGU5V9JN/`). O que funciona nela e copiamos:
- **Quem**: um boneco simples e simpático que É o espectador (lá: magrinho de cabelo cacheado, regata branca, bermuda azul, no quarto). Fala na 2ª pessoa ("teu braço", "tu aperta"): o personagem é "você".
- **Quando**: aparece do 1º ao último segundo da referência; no nosso formato entra logo depois do gancho (2–6 s) com a dor, volta no meio (o corpo dele por dentro / o resultado / o jeito errado) e fecha **resolvido** (perto do CTA e/ou comparação Dia 1 cinza x Dia 30 colorido).
- **Dor**: a situação concreta e um pouco vergonhosa que o público vive (perder pro pote de palmito, braço palito, mão tremendo). Mostre com o corpo: tremedeira, gota de suor, boca de esforço, desistir com flash vermelho.
- **Ligação com o produto**: o mesmo personagem usa o produto no dia a dia (vendo série, no ônibus) e vence a dor (abre o pote fácil, confete). A pergunta final volta para a dor ("qual pote já te venceu?").
- **Como fazer**: `lib/blender/clay_actor3d.py` (olhos com brilho, respiração, idle, poses). Espécie e acting ficam livres. Proibido `character3d.py`, stock/rigado e humano de blocos. Registre todo gesto com `EVF` (vira som).
- `prerenderChecks.relatableCharacter = true` + `prerenderNotes.relatableCharacter` dizendo onde ele aparece; `deliverable.character` com quem/dor/onde aparece/ligação.

## Regras visuais
- 3D feito à mão no Blender (`blender/clay3d.py`): massinha fosca, cores sólidas suaves, céu em gradiente + chão, luz de estúdio macia (área grande), sombras suaves, câmera com zoom/pan LINEAR suave. Nada de textura realista.
- Pelo menos 1 corte transversal mostrando o mecanismo (miolo em cor contrastante) na anatomia, no efeito ou no fenômeno — nunca cortando ou abrindo o produto.

## Produto real: PROIBIDO recriar ou modelar o produto em código (obrigatório desde 24/12/2026, 08:42 BRT, pedido do Arthur)
- **PROIBIDO recriar ou modelar o produto em código** no Blender (malhas procedurais, props 3D) ou em qualquer outra ferramenta.
- **PROIBIDO inventar ou mostrar peças/mecanismos internos do produto que não existem no produto original.** Motivo real: o Arthur tomou uma restrição no TikTok por representação enganosa depois que um vídeo recriou um irrigador bucal no Blender em 3D e mostrou partes internas inexistentes no produto original.
- **Sempre que falar do produto ou mostrá-lo em tela**, inclusive dentro de cenas 3D e na capa (`cover.jpg`), **use APENAS as imagens/fotos ou os vídeos originais reais do produto** (recorte de `assets/cutout/` ou tomada real), que pode flutuar, ganhar sombra, pedestal e props de cenário ao redor.
- Pode modelar em 3D o que **não** é o produto: personagem, anatomia humana (dente, coluna, pele, fibra muscular), metáforas visuais, cenários, gráficos e efeitos.
- Regra completa: `AGENTS.md` › 2.1.
- Troca de visual (corte ou mudança forte) a cada 2–3 s.
- Legenda karaoke (padrão 3D v3): 1–3 palavras por vez, CAIXA ALTA, branco ExtraBold (Baloo 2) com contorno grosso, palavra atual em amarelo, centro-baixo (y≈1365), pelos timestamps da voz.
- Pílulas/balões no topo (y≈330 e 448): azul numerada ("1 · atrito 🔥"), branca de detalhe, vermelha p/ erro/mito, verde p/ ok, amarela p/ dica e vendidos; ícones em círculo com check/X. Todo pop com SFX.
- Produto real: foto recortada (GrabCut clássico, sem IA), bordas cortadas saindo pela borda do quadro, sombra suave no chão.
- PROIBIDO gerar imagem/vídeo com IA. Voz/música ElevenLabs são permitidas.

## Áudio
- Voz ElevenLabs no modelo mais novo **eleven_v4**. **Will** `CstacWqMhJQlnfLPxRG4` é o narrador padrão quando a referência não pede outra voz (desde 28/12/2026). Boas práticas v4: audio tags em colchetes antes do trecho ([excited], [curious], [surprised], [short pause]…, trocando só quando o tom muda), pontuação para o ritmo (vírgula/ponto/reticências/travessão), MAIÚSCULA rara para ênfase, números e preços na forma escrita normal do pt-BR (o v4 lê certo), sem voice_settings; generations_count 1. Se o eleven_v4 sumir do MCP, usar eleven_v3 e avisar. Tom de explicador animado e rápido (~150 palavras/min+), pode acelerar 5% (atempo 1.05). Timestamps por palavra: `hyperframes transcribe` (parakeet). No deliverable.json: `voice: {name:'Will', voiceId:'CstacWqMhJQlnfLPxRG4', model:'eleven_v4'}` (o validador confere).
- **Elenco multi-voz (desde 22/12/2026):** quando houver mais de 1 personagem falando, use `voiceSegments` em `script.json` com vozes secundárias curadas de `factory voices` (`tsf/voices.py`; nunca vozes rejeitadas). `factory voice <slug>` costura automaticamente com igualação de volume e pausa natural e registra `voice.cast` no `deliverable.json`; no modo manual ElevenLabs Web use `factory voice <slug> --guide`.
- SFX `padrao-v1` (sound-library): ding no gancho, swoosh em todo corte, plop em cada pílula/ícone, brilho no momento satisfatório, notificação no "baratinho", pop-click no CTA.
- Música `music/lofi-bed-v1.mp3` em loop com crossfade, ~23 dB sob a voz. Master -14 LUFS, pico ≤ -1,5 dBTP.

## Regras mantidas
- Legenda do post (obrigatório desde 15/12/2026): texto curto + no máximo 5 hashtags — exatamente uma `#tiktokshopbrasil` e as outras tags grandes e ativas do nicho, com 50 mil posts ou mais (nunca abaixo de 15 mil); nunca `#fyp`, `#foryou`, `#viral` (nem `#fy`, `#parati`, `#pravoce`, `#foryoupage`). Antes de entregar, confira o volume real de CADA hashtag no endpoint público `https://www.tiktok.com/api/challenge/detail/?challengeName=<tag>` (campo `stats.videoCount`, helper `tools/check-hashtags.py`) e grave em `hashtagCounts` no `deliverable.json`.
- `cartCta`: CAIXA ALTA "<PRODUTO> AQUI" ≤ 30 caracteres; nunca "carrinho laranja" nem cor. O CTA falado usa o nome do produto.
- Entrega: video.mp4, video-web.mp4 (≤ 8 MB), cover.jpg (capa dedicada, `docs/CAPA_PADRAO.md`), deliverable.json (caption, hashtagCounts, productName, cartCta, `referenceUrl` do TikTok, `audioUrl`/`audioLabel` opcionais quando o som for reutilizado do TikTok, coverNotes, checks). O app de postagem mostra vídeo, capa, legenda e o link de referência. Sem Creator Search Insights.
- Edição de alto nível (desde 28/12/2026): tipografia cinética, color grading CC, camera float, speed ramps, flashes e tremor sincronizados com a música, sempre adaptados ao vídeo. Nunca crave clipe ou template fixo (`AGENTS.md` › 2.4). Formatos `drop-aura` e `surprise-reveal`: `AGENTS.md` › 2.5. Produto só em foto ou vídeo original real.

## Ferramentas
- Blender 4.5.17 LTS: detectado pelo `factory doctor` (instalado por `python scripts/setup.py --blender` em `.tools/`, ou `BLENDER_BIN`) (headless: `blender -b -P script.py -- args`).
- `blender/clay3d.py`: materiais massinha/tricô, rig de luz, câmera/movimento, corte transversal (boolean), blob metaball, fibras, pop/spin.
- `blender/overlay_lib.py`: legendas, pílulas, ícones, título, seta pro carrinho.
- Exemplo completo: `examples/extratora-wap-3d-v1/blender/extratora_3d.py` (cenas) + `scripts/compose.py` (overlay, mix, capa).

## Render (obrigatório, validado no papa-bolinhas-3d-v2)
- **30 fps de verdade em TODA cena (passo 1). Proibido cena de imagem parada com zoom** e proibido renderizar a 7,5/15 fps e repetir frames (v1 ficou travado por isso).
- **Um motor só no vídeo inteiro**: Cycles CPU (esta máquina não tem GPU; Eevee via llvmpipe dá 35–60 s/frame). Nunca misturar Eevee e Cycles.
- Configuração que funcionou: 720x1280 (ampliado para 1080x1920 com lanczos + unsharp leve no compose), Cycles 4 amostras, adaptive sampling 0,04, OpenImageDenoise com albedo+normal (prefilter ACCURATE), bounces 3/1/1, persistent data ligado.
- Paralelo: 2 processos × 4 threads (= 8 núcleos), jobs de até 42 frames (`--range a b`), `use_overwrite=False` para retomar após interrupção (frames prontos não são refeitos). Script: `papa-bolinhas-3d-v2/blender/render_final.sh` + `jobs.txt`.
- Custo medido: ~8–9 s/frame por processo nas cenas cheias (corte transversal), ~2 s nas cenas do produto; ~1.640 frames ≈ 2 h com a CPU livre.
- Produto real: recorte em 2.5D flutuando/girando de leve sobre fundo 3D animado (bolinhas flutuando), nunca foto parada.
- Acento quente do formato: brilho/flash vermelho-laranja no "jeito errado" e no momento do corte (`glow_disc` + `red_flash` no script de cenas).
- Tricô: material `vknit` (pontos em V procedurais), não listras.
- Áudio: `tools/sfx-place.py` com a timeline (cortes/pílulas/momentos) → `tools/audio-qa.py critique` tem que PASSAR (ver SFX_STANDARD.md, SFX v2).

## Som v3 — efeito em TODO evento visual (adicionado em 14/12/2026; detalhes em `SFX_STANDARD.md` › "SFX v3 — densidade")
Referência de som: @curiio.lab (5,5 M views; análise em `examples/ref-analyses/ref2/ANALISE.md`). No explicador 3D **tudo que se mexe ou aparece tem som próprio, no frame**: câmera (zoom-in = whoosh de avanço, zoom-out = whoosh invertido), objeto que cresce/encolhe (boing ↑/↓), aparece/some (pop), legenda (tick), corte/transição (whoosh 0,12 s antes), slide, giro, contador (trem de ticks), golpes repetidos (tick por golpe), impacto/aterrissagem (batida), partículas (brilho) e ação contínua (textura).
- O script de cenas Blender/overlay **exporta `visualEvents`** (toda keyframe de escala/posição/rotação/visibilidade/câmera e toda entrada de legenda/ícone, com `t` = frame/fps) para `audio/timeline.json`.
- Depois do render (sem áudio): `tools/motion-scan.py` → `tools/sfx-place.py --motion-events` → `tools/audio-qa.py critique --video`. Limites v3: ≥ 0,10 s entre efeitos de tipos diferentes, ≤ 24 distintos por 10 s, nenhum trecho > 3,5 s sem efeito, média ≥ 4 por 10 s. Validador exige `sfxProfile: "padrao-v3"` + `sfxPlan`.
- A referência real é seletiva e longa (sons de 1–3 s com ticks dentro; a 2ª metade bem mais densa) e **sem música**; nosso v3 é mais estrito (todo evento tem som). Se ficar carregado, simplifique o que se mexe na cena, não tire o efeito.

## Qualidade técnica 3D (referência `tapete-gelado-cachorro-3d-v1`)

Desde 28/12/2026 o diorama clay **não** é molde visual obrigatório. Copie o ofício técnico (luz, material, câmera viva, profundidade, foto real, compose, QA), nunca o personagem, a sala ou o produto. O visual segue o blueprint da referência.

Quando a referência pedir clay/diorama, a **Regra das 3 Camadas** continua útil em cada shot (`def sNN()`):

1. **Camada 1 — Herói / Ação principal:** personagem clay com vida (`clay_actor3d`), corte transversal da anatomia/efeito/fenômeno, mecanismo animado (que não seja o produto) ou foto original real do produto.
2. **Camada 2 — Diorama 3D completo em profundidade:** `diorama3d.build_interior` / `build_furnished_diorama` ou ambiente de `scene_kit3d` com **≥ 4–6 elementos 3D**.
3. **Camada 3 — Elemento dinâmico / infográfico 3D:** ondas, brilhos, setas térmicas, ventilador, termômetro ou infográfico de `scene_kit3d`.

Padrões técnicos:
- **Render:** Cycles, AgX Punchy, exposure 0.15, 720x1280, 6 amostras, OIDN. Compose sobe para 1080x1920 com Lanczos + unsharp.
- **Câmera:** `setup_camera` com TRACK_TO, DOF quando o close pedir, movimento bezier contínuo.
- **Luz:** `set_world_and_lights('hot'|'cool'|'studio')` em 3 pontos.
- **Produto:** só `real_product_plane` / `hero_photo_stage` com a foto original. Nunca malha do produto.
- **Capa:** `s_cover()` com composição própria; o compose prefere `frames/s_cover/f_0001.png`.
- **Proibido:** `character3d`/`character_v2`, stock/rigado, humano de blocos.
- **Skills e auditoria:** `.agents/skills/blender-3d-director/SKILL.md`, `factory blender` + `python tools/audit-3d-scene.py`, frames `--test` incluindo `s_cover:1`.

