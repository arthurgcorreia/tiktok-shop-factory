# Padrão de efeitos sonoros — `padrao-v1` (obrigatório)

Camada fixa de efeitos para todo vídeo de TikTok Shop, **exceto Aura Drop**.

**Exceção Aura Drop (`drop-aura`):** somente o phonk famoso, sem efeitos sonoros, narração ou voz; cortes e efeitos visuais nas batidas; um único texto central adaptado ao público do produto. Use `tools/aura-drop-edit.py`. Veja `AGENTS.md` › 2.5. Esta instrução de SFX continua valendo para os outros formatos. Os arquivos vêm só de `sound-library/` (ver `sound-library/MANIFEST.md` e `manifest.json`). Nada é inventado nem gerado por vídeo.

## Conjunto fixo e posicionamento
| Momento | Arquivo padrão | Onde entra | Nível sob a voz | data-volume |
|---|---|---|---|---|
| Gancho ("lâmpada acendendo") | `sound-library/hook/hook-lampada-padrao-v1.wav` | 0,00–0,30 s, na primeira palavra da dor | -10 dB | 0.40 |
| Transição | `sound-library/transition/transition-swoosh-padrao-v1.wav` | todo corte de cena, começando 0,12 s antes do corte | -14 dB | 0.25 |
| Revelação antes→depois | `sound-library/reveal/reveal-sparkle-padrao-v1.wav` | no frame em que o split/wipe do antes/depois abre (1x) | -10 dB | 0.40 |
| Notificação | `sound-library/notification/notification-chime-padrao-v1.wav` | na âncora de valor ("menos de R$ X"), máx. 1x | -12 dB | 0.32 |
| CTA | `sound-library/cta/cta-pop-click-padrao-v1.wav` | quando o botão "<PRODUTO> AQUI" aparece / na fala "toca no …" (1x) | -10 dB | 0.40 |

Música de fundo: `music/lofi-bed-v1.mp3`, ~23 dB abaixo da voz (fade-in 1,2 s, fade-out 1,8 s). Mix final: -14 LUFS, pico ≤ -1,5 dBTP.

## Evidência (pesquisa de 13/12/2026)
- Guia de SFX para TikTok: whoosh/swoosh em troca de cena, pop/click quando nome/preço/legenda aparece, ding de "ideia/lâmpada" no destaque, impacto/brilho na revelação — https://www.storycut.com/sound-effects/tiktok
- Coleção "Idea Sparks" (som de ideia/lâmpada usado por criadores) — https://uppbeat.io/sfx/collection/idea-sparks
- Som "idea" em botões de sons populares em PT — https://soundinstants.com/pt/sound/idea
- Efeitos por trás de trends virais (whoosh no corte, shutter/brilho no antes/depois) — https://tiktoksfx.com/viral-tiktok-sounds/
- Licenças: Mixkit https://mixkit.co/license/#sfxFree · Freesound CC0 https://creativecommons.org/publicdomain/zero/1.0/ · Pixabay https://pixabay.com/service/license-summary/
- Limite honesto: não há base pública com medição de quais SFX os maiores criadores BR de TikTok Shop usam; o padrão segue o formato que aparece nos guias e nos vídeos de achadinhos (ding no gancho, swoosh nos cortes, brilho na revelação, pop no CTA).

---

## SFX v2 — sound design guiado pela timeline + "ouvido" obrigatório (travado em 14/12/2026)

Origem: reel do @_wesley.ia (https://www.instagram.com/reel/Dfe3f12Bbyg/), análise em (notas originais fora do repo). Complementa o `padrao-v1` acima (os arquivos padrão e os pontos fixos continuam valendo). Onde houver conflito de nível/posicionamento, vale esta seção.

### Ferramentas (instaladas uma vez, reutilizadas sempre)
| Etapa do reel | Ferramenta real | O que usamos |
|---|---|---|
| Buscar/baixar som livre | Openverse API `https://api.openverse.org/v1/audio/?q=...&license=cc0,pdm,by` (sem chave; anônimo: 100 req/min, 1000 req/dia) | `node tools/sfx-search.mjs search\|add\|renormalize\|manifest-md` |
| Timeline → efeito no frame exato | Clipwing **real-sfx** (skill, https://github.com/Clipwing/skills, https://clipwing.pro/skills/real-sfx) — clonada em `vendor/clipwing-skills/`; depende de bibliotecas de som do usuário (nenhuma configurada aqui) | `audio-venv/bin/python tools/sfx-place.py` (equivalente com as nossas regras e a nossa biblioteca) |
| Ouvir e criticar | **earshot** (MIT, https://github.com/Leonxlnx/earshot) — instalado em `audio-venv` (`earshot critique`, `earshot forge`, `earshot rank`) | `audio-venv/bin/python tools/audio-qa.py critique` (gate obrigatório) + `earshot critique` como segunda opinião opcional |

### 1. De onde vem o som (ordem obrigatória)
1. **Biblioteca primeiro**: `sound-library/` (padrao-v1 + candidatos v2). 
2. Se a biblioteca não tiver o som certo para um momento novo (ex.: sucção, squish, clique, motor no 3D): **Openverse**, só com licença **CC0, PDM ou CC BY** (BY exige registrar a atribuição em `manifest.json > attribution` e copiar para `deliverable.json > audio.attributions`). Nunca NC, ND ou SA. Baixar com `tools/sfx-search.mjs add`, que normaliza e registra no manifesto. Depois disso o arquivo fica na biblioteca para sempre.
3. **Último recurso**: síntese procedural em código (`earshot forge` ou `earshot make`), só se 1 e 2 não tiverem opção segura; registrar no deliverable (`audio.forged`: som, motivo).
4. Nunca gerar efeito por vídeo com modelo de IA de áudio; nunca usar som de licença duvidosa.
5. Os padrões do `padrao-v1` **não mudam** por causa de um candidato novo. Trocar um padrão exige marcar aqui.

### 2. Posicionamento (timeline)
- Todo vídeo tem uma **timeline de som** (cortes, pop-ups, revelação, mecanismo 3D, preço/prova social, CTA) com tempos e as palavras da voz com tempo. Os efeitos são colocados por `tools/sfx-place.py` (ou importados do projeto HyperFrames com `--from-hyperframes`), **encaixados no frame exato** (erro permitido: 0 frames).
- Corte de cena: o whoosh começa 0,12 s antes do corte, e o corte nunca fica seco. **Corte seco sem som = falha.**
- Pop-ups de ícone/legenda/card: pop curto (`popup/`), ancorado pelo pico do som.
- Mecanismo 3D satisfatório: sucção/slurp, squish, clique, motor (`satisfying/`, `mechanical/`) no frame em que a ação acontece.
- Prova social "+X mil vendidos" / produto real entrando: caixa registradora/moeda (`cash/`), máx. 1x.
- Eventos podem ser ancorados em palavra: `{"type":"cta","word":"toca"}`.
- Espaçamento mínimo entre efeitos: **0,25 s** (sai o de menor prioridade: hook/cta > reveal > price/proof > cut > mecanismo > popup).
- Densidade máxima: **6 efeitos em qualquer janela de 10 s**.
- Gancho: começa entre 0,00 e 0,30 s.

### 3. Níveis e ducking
- Níveis sob a voz (voz a -16 LUFS, arquivos a -18 LUFS): hook/reveal/cta -10 dB · price/proof/mecanismo -12 dB · cut/popup/whir -14 dB.
- Efeito que cai em cima de fala: -2 dB extra.
- **Sidechain**: a camada de efeitos abaixa até 4 dB enquanto a voz fala; a música abaixa até 3 dB (attack 5 ms, release 150 ms). Efeito nunca pode ficar acima da voz durante a fala (máx. -3 dB vs. voz+música).
- Música ~23 dB sob a voz durante a fala (±5 dB).
- Mix final **-14 LUFS** (±1 no gate; alvo ±0,5), pico verdadeiro ≤ -1,0 dBTP (alvo ≤ -1,5), sem clipping.

### 4. Gate obrigatório de escuta (audio-qa)
Depois do master e antes de marcar pronto:
```
audio-venv/bin/python tools/audio-qa.py critique <pasta>/video.mp4 --plan <pasta>/audio/plan.json \
  --deliverable <pasta>/deliverable.json --voice <voz.wav> --music <trilha> --out <pasta>/qa/audio
```
Ele mede: LUFS/pico/clipping; presença e sync de cada efeito (0 frames); nível de cada efeito vs. voz+música no instante; corte seco; buracos de silêncio (≥ 0,6 s); densidade por 10 s; música sob a voz; inteligibilidade (re-transcreve o mix e compara com o roteiro: WER ≤ 20% e no máx. 6 pontos acima da voz sozinha). Gera `report.json`, `report.md` e `qa.png` (onda + espectrograma + loudness com marcadores). **Reprovou = vídeo não está pronto**; corrigir e rodar de novo.
No deliverable.json: `sfxTimelinePlaced: true`, `audioQaPassed: true`, `audioQaReport: "<caminho do report.json>"`, `sfxProfile`: `"padrao-v1"` ou `"padrao-v2"`.


---

## SFX v3 — densidade (adicionado em 14/12/2026; perfil `padrao-v3`, obrigatório no formato 3D)
**Origem:** vídeo viral @curiio.lab (5,5 M views, tutorial 3D "raspador de língua"), medido em `examples/ref-analyses/ref2/ANALISE.md`; pedido do Arthur: "bastante efeito sonoro quando inicia um zoom, quando retorna um zoom, quando algo cresce" — e, em seguida, o esclarecimento de que zoom-in, zoom-out e crescer eram só **exemplos**.
Este v3 **substitui** o espaçamento mínimo de 0,25 s e a densidade máxima de 6/10 s do v2 (o v2 continua valendo só para timelines legadas marcadas `"sfxProfile":"padrao-v2"`).

### Regra geral (genérica, não é uma lista de 3 eventos)
**Todo evento visual de movimento ou aparição recebe o PRÓPRIO efeito, no frame exato em que o movimento começa.** Evento visual = qualquer coisa que se mexe, cresce, encolhe, entra, sai, aparece, some, gira, desliza, conta, bate, explode em partículas ou troca de cena: movimento de câmera, zoom-in/out, escala (↑/↓), objeto/ícone/pílula/legenda que surge ou some, pop-up, transição/corte, rotação, slide, contador, golpe repetido (escovada), impacto/aterrissagem, partículas, textura contínua (arrastar, escorrer).
Sem efeito no evento = **o plano e o validador falham**. Não existe "esse movimento é pequeno demais": ou entra em `visualEvents` com efeito, ou não se mexe.

### Mapa evento → som (biblioteca `sound-library/`, tudo CC0, sem IA)
| evento visual (`type`) | som padrão | nível sob a voz | âncora |
|---|---|---|---|
| `zoom_in` (câmera/objeto avança) | `transition/zoomin-electronic-whoosh-ov5` (alt `zoomin-windy-swoosh-ov6`) | -11 dB | início do movimento −0,03 s |
| `zoom_out` (volta/afasta) | `transition/zoomout-backwards-whoosh-ov7` (whoosh invertido: o pico cai no fim do zoom) | -11 dB | início −0,03 s |
| `camera_move` / pan / push longo | `transition/camera-energy-riser-ov8` | -12 dB | início −0,03 s |
| `transition` / `cut` (troca de cena) | `transition/transition-swoosh-padrao-v1` | -12 dB | 0,12 s ANTES do corte |
| `slide_in` / `slide_out` | `slide-swipe-whoosh-ov9` / `slide-swoop-ov10` | -12 dB | início |
| `rotate` / giro | `transition/rotate-up-swish-ov11` | -12 dB | início |
| `grow` / `scale_up` (algo cresce, barra sobe) | `grow/grow-boing-ov1` (alt `grow-funny-boing-ov2`) | -11 dB | início do crescimento |
| `shrink` / `scale_down` | `grow/shrink-boing-down-ov3` | -12 dB | início |
| `appear` / `popup` (ícone, pílula, card surge) | `popup/popup-bubble-pop-ov1` | -15 dB | pico do som no frame |
| `disappear` | `popup/disappear-bubble-pop-out-ov4` | -15 dB | pico no frame |
| `text_pop` (legenda/palavra) | `mechanical/click-soft-ui-ov1` | -17 dB | pico no frame |
| `counter` (número/barra enchendo) | `tick/tick-click-ov1` em **trem**: `{"count":8,"every":0.1}` | -18 dB | 1º tick no início |
| `stroke` (golpe repetido: escovada, batida) | `tick/tick-clock-ov2` em trem | -17 dB | cada inversão do gesto |
| `impact` / aterrissagem | `impact/impact-low-hit-ov1` (alt `impact-soft-hit-ov2`) | -11 dB | pico no frame |
| `particles` (explosão de partículas) | `reveal/reveal-sparkle-ov1` | -14 dB | início |
| `loop` (textura contínua: arrastar, água) | `texture/texture-scrape-ov1` repetido por `dur` | -14 dB | início, fade 30 ms |
| semânticos (como no v2) | `hook`, `reveal`, `price`, `proof`, `cta` | -10/-12 dB | como no v2 |
Aliases aceitos: `scale_up→grow`, `scale_down→shrink`, `pop→popup`, `swipe→slide_in`, `spin→rotate`, `tick→counter`, `scrub→stroke`, `burst→particles`, `push|pan→camera_move`, `land→impact`, `text|caption→text_pop`. `zoom` sozinho é erro (diga `zoom_in` ou `zoom_out`). Tipo novo = acrescentar em `RULES` de `sfx-place.py` + som na biblioteca + `TYPE_TARGET`/`NAME_PT` de `audio-qa.py`.
Um evento pode usar outro arquivo: `{"type":"grow","t":4.1,"file":"grow/grow-funny-boing-ov2.wav"}`. Variar o arquivo entre eventos seguidos do mesmo tipo (não repetir o mesmo whoosh 3x seguidas).

### Limites do v3 (medidos na referência, depois ampliados)
- Referência: **38 sons distintos em 67 s (0,57/s)**, pico de **12 em 10 s**; contando cada tick dentro de trens/risers, **234 inícios (3,5/s)**, pico 75 em 10 s; gap mínimo entre sons distintos 0,17 s (p10 0,19 s); entre ticks de um trem 0,07 s; 35% do vídeo tem algum efeito tocando; **sem música**, só voz + efeito.
- **v3:** mínimo **0,10 s** entre efeitos de tipos diferentes (camadas permitidas: corte + pop + zoom no mesmo frame soam juntos); mínimo **0,07 s** entre ticks de um trem; **no máx. 24 efeitos distintos por 10 s** (um trem de ticks conta 1); **nenhum trecho > 3,5 s sem efeito**; média ≥ 4 efeitos por 10 s.
- Mesmo tipo + mesmo arquivo a menos de 0,10 s (0,07 s se for tick) = duplicata (sai o de menor prioridade).

### Níveis (medidos na referência: RMS do efeito vs RMS da voz em fala)
Efeitos curtos (< 0,3 s): mediana **-20 dB**; médios (0,3–1 s): **-10,6 dB**; longos (≥ 1 s): **-9,3 dB**. Ou seja: whoosh/riser/impacto perto de -10 dB, ticks e pops bem baixos (-15 a -18 dB). Os níveis da tabela seguem isso (antes: cut/popup -14 dB). O sidechain (até 4 dB) e o "-2 dB em cima de fala" do v2 continuam. Sem música sob a voz era a referência; aqui a música (-23 dB) continua opcional.

### Como montar a timeline (3D / Blender / HyperFrames)
1. O script de cenas **exporta `visualEvents`**: toda keyframe de escala, posição, rotação, visibilidade, câmera e toda aparição de legenda/ícone vira `{"type":"grow","t":4.07,"label":"nuvem cresce"}` (`t` em segundos = frame/fps). Contador/golpes: `count` + `every` (≥ 0,07 s) ou `dur` + `every`.
2. Prova independente no vídeo renderizado: `audio-venv/bin/python tools/motion-scan.py video-sem-audio.mp4 --out audio/motion-events.json` (detecta corte, zoom_in, zoom_out, camera_move, appear por fluxo óptico).
3. `audio-venv/bin/python tools/sfx-place.py audio/timeline.json --out audio/out --motion-events audio/motion-events.json`: os `visualEvents` da timeline + os detectados viram cues (um efeito por evento; os explícitos em `events` têm preferência) e sai erro (exit 1) se algum evento ficar sem efeito, se houver trecho > 3,5 s sem efeito ou densidade acima do limite.
4. `audio-venv/bin/python tools/audio-qa.py critique video.mp4 --plan audio/out/plan.json --video <render-sem-áudio ou video.mp4> --voice ... --out qa/audio`: além do gate do v2, **reprova** cada evento do plano e cada movimento detectado no vídeo que não tenha efeito entre −0,20 s e +0,10 s do início do movimento ("00:13.7 • zoom_in detectado no vídeo sem efeito • adicionar whoosh de zoom-in no frame 410"). Cada efeito cobre no máximo UM evento.
5. `deliverable.json`: `"sfxProfile": "padrao-v3"`, `"sfxPlan": "audio/out/plan.json"`, `"audioQaReport"`. `tools/validate-deliverable.mjs` **reprova** 3d-explainer fora do v3, plano com erro/evento sem efeito, densidade fora do limite, trecho vazio e relatório do audio-qa sem varredura do vídeo.
Sobre a presença por correlação: efeitos curtos (< 0,3 s: ticks, pops, batidas) em mix denso saem como AVISO ("conferir de ouvido") em vez de FALHA, porque a correlação não os localiza; o instante deles vem do plano (`startSample`). Os longos continuam com a checagem de 0 frames.

### Honestidade sobre a referência
Nos 55 movimentos que o `motion-scan` acha na @curiio.lab, só **12 (22%)** têm um som distinto começando entre −0,20 s e +0,10 s do início do movimento (56% se contar tiques internos de trens/risers; 3 de 10 cortes). A referência é **seletiva, alta e longa** (risers de 1–3 s com dezenas de ticks, a segunda metade bem mais densa), não "um som por movimento". O v3 é **mais estrito** que ela de propósito (pedido do Arthur: efeito em todo evento visual). Se a mixagem ficar poluída no teste de escuta, reduzir movimentos na cena, não efeitos no plano.

### Sons novos (14/12/2026, Openverse/Freesound, todos CC0 — nenhuma atribuição necessária; fonte e URL no `manifest.json`/`MANIFEST.md`)
zoomin-electronic-whoosh-ov5 (martian) · zoomin-windy-swoosh-ov6 (qubodup) · zoomout-backwards-whoosh-ov7 (SlavicMagic) · camera-energy-riser-ov8 (magnuswaker) · slide-swipe-whoosh-ov9 (qubodup) · slide-swoop-ov10 (Streety) · rotate-up-swish-ov11 (hz37) · grow-boing-ov1 (magnuswaker) · grow-funny-boing-ov2 (se2001) · shrink-boing-down-ov3 (pan14) · disappear-bubble-pop-out-ov4 (tsidilin) · tick-click-ov1 (malle99) · tick-clock-ov2 (trullilulli) · impact-low-hit-ov1 (Faulkin) · impact-soft-hit-ov2 (Krokulator) · texture-scrape-ov1 (AntumDeluge). Dois deles (`slide-swoop-ov10`, `impact-low-hit-ov1`) vieram com canais em oposição de fase (somavam a -16 dB em mono) e foram convertidos para dual-mono; **conferir fase/mono-compatibilidade de todo som novo** antes de adotar.
