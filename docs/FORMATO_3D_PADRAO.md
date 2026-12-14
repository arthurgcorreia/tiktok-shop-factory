# FORMATO 3D PADRÃO (obrigatório desde 14/12/2026)

Todo vídeo de TikTok Shop do Arthur segue este formato, sem desvio. Ele substitui o antigo "gancho de dor / antes-depois com fotos do anúncio / amiga contando" como estrutura principal.
Referência viral: @dicasdaloli, adesivo de espinha (60 s, 3,9 mi views), em `examples/ref-analyses/ref1-ANALISE.md` (o vídeo não vai pro git; baixe com `factory analyze <link>`).
Primeiro vídeo no padrão: `examples/papa-bolinhas-3d-v2/` (aprovado) e `examples/extratora-wap-3d-v1/` (mais recente).

## Por que funciona
Mostra o INVISÍVEL (o mecanismo por dentro, em corte), dá satisfação visual, abre com curiosidade educativa ("Como funciona X") + imagem estranha, derruba um mito, compara com o jeito errado, troca de visual a cada 2–3 s e só mostra o produto real no fim, com prova social. Parece aula, não anúncio.

## Estrutura (45–60 s; % do tempo)
| % | Beat | O que aparece |
|---|---|---|
| 0–4% (0–2 s) | Gancho | close 3D estranho do problema + título "Como funciona o/a X?" (ding de lâmpada) |
| 4–17% | Problema por dentro | de onde vem o problema (ex.: fibras virando bolinha) em corte transversal |
| 17–38% | Mecanismo | o produto em 3D, a peça escondida, o mecanismo agindo em CORTE TRANSVERSAL, resultado satisfatório |
| 38–52% | Mito | "X estraga/dói/…?" → "Não!" + explicação visual (ícone riscado / check) |
| 52–62% | Jeito errado | comparar com o que as pessoas fazem (dedo, gilete, espremer…) e por que piora (tom vermelho) |
| 62–73% | Dica de uso | "Só um detalhe:" melhor jeito/momento de usar |
| 73–80% | PRODUTO REAL | recorte de FOTO REAL do anúncio (sem textos/selos) composto no cenário 3D, entra só aqui |
| 80–88% | Como usar | passo a passo rápido em 3D (vista de cima) |
| 88–92% | Prova social | selo "+X mil vendidos" |
| 92–100% | CTA | "tá baratinho, toca em <PRODUTO> aqui embaixo" + seta animada pro canto inferior esquerdo + pílula "<PRODUTO> AQUI" + pergunta pra comentar |

## Regras visuais
- 3D feito à mão no Blender (`blender/clay3d.py`): massinha fosca, cores sólidas suaves, céu em gradiente + chão, luz de estúdio macia (área grande), sombras suaves, câmera com zoom/pan LINEAR suave. Nada de textura realista.
- Pelo menos 1 corte transversal mostrando o mecanismo (miolo em cor contrastante).
- Troca de visual (corte ou mudança forte) a cada 2–3 s.
- Legenda: 1–2 palavras por vez, minúsculas, branco ExtraBold (Baloo 2) com contorno azul-marinho grosso, centro da tela (y≈1130), palavra a palavra pelos timestamps da voz.
- Pílulas/balões no topo (y≈330 e 448): azul numerada ("1 · atrito 🔥"), branca de detalhe, vermelha p/ erro/mito, verde p/ ok, amarela p/ dica e vendidos; ícones em círculo com check/X. Todo pop com SFX.
- Produto real: foto recortada (GrabCut clássico, sem IA), bordas cortadas saindo pela borda do quadro, sombra suave no chão.
- PROIBIDO gerar imagem/vídeo com IA. Voz/música ElevenLabs são permitidas.

## Áudio
- Voz ElevenLabs **Will** `CstacWqMhJQlnfLPxRG4` (masculina), SEMPRE no modelo mais novo **eleven_v4** (padrão permanente desde 14/12/2026, pedido do Arthur; substitui a Keren). Boas práticas v4: audio tags em colchetes antes do trecho ([excited], [curious], [surprised], [short pause]…, trocando só quando o tom muda), pontuação para o ritmo (vírgula/ponto/reticências/travessão), MAIÚSCULA rara para ênfase, números e preços na forma escrita normal do pt-BR (o v4 lê certo), sem voice_settings; generations_count 1. Se o eleven_v4 sumir do MCP, usar eleven_v3 e avisar. Tom de explicador animado e rápido (~150 palavras/min+), pode acelerar 5% (atempo 1.05). Timestamps por palavra: `hyperframes transcribe` (parakeet). No deliverable.json: `voice: {name:'Will', voiceId:'CstacWqMhJQlnfLPxRG4', model:'eleven_v4'}` (o validador confere).
- SFX `padrao-v1` (sound-library): ding no gancho, swoosh em todo corte, plop em cada pílula/ícone, brilho no momento satisfatório, notificação no "baratinho", pop-click no CTA.
- Música `music/lofi-bed-v1.mp3` em loop com crossfade, ~23 dB sob a voz. Master -14 LUFS, pico ≤ -1,5 dBTP.

## Regras mantidas
- Legenda do post: texto curto + no máximo 5 hashtags (1 TikTok Shop + nicho + produto); nunca #fyp #foryou #viral.
- `cartCta`: CAIXA ALTA "<PRODUTO> AQUI" ≤ 30 caracteres; nunca "carrinho laranja" nem cor. O CTA falado usa o nome do produto.
- Entrega: video.mp4, video-web.mp4 (≤ 8 MB), cover.jpg (frame 3D forte + título), deliverable.json (searchTerm, caption, productName, cartCta, checks).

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
