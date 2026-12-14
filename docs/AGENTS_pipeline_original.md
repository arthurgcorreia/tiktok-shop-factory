> Arquivo HISTÓRICO: AGENTS.md original do pipeline no computador do assistente (os caminhos /workspace não existem neste repo). A regra vigente é o AGENTS.md da raiz.

# Pipeline de vídeos TikTok Shop (Arthur Gonçalves) — estrutura canônica

Tudo em pt-BR. Fuso America/Sao_Paulo. **Formato obrigatório desde 14/12/2026: explicador 3D "como funciona" feito à mão no Blender — ver `FORMATO_3D_PADRAO.md` (substitui o formato antigo de gancho de dor + fotos do anúncio).** Overlay 2D em Pillow (`blender/overlay_lib.py`) ou HyperFrames. Produto real só como foto recortada no fim. Proibido gerar imagem/vídeo com IA.

## Estrutura
- `FORMATO_3D_PADRAO.md`: formato obrigatório (estrutura, visual, áudio, ferramentas).
- `blender/`: `clay3d.py` (cenas 3D reutilizáveis) e `overlay_lib.py` (legendas/pílulas/seta).
- `templates/blender-3d-explainer/`: modelo de cenas + composição.
- `PRE_RENDER_CHECKLIST.md`: regras obrigatórias (ler antes de cada vídeo).
- `SFX_STANDARD.md`: camada de efeitos `padrao-v1`.
- `sound-library/` (+ atalho `sfx/`): biblioteca permanente de efeitos (Mixkit + Freesound CC0), com `manifest.json` e `MANIFEST.md`. Nunca baixar/gerar efeito novo por vídeo.
- `music/lofi-bed-v1.mp3`: trilha de fundo reutilizável (já no nível da v3; usar data-volume 0.71 com a voz a -16 LUFS).
- `templates/hyperframes-starter/`: projeto HyperFrames base (6 cenas + legendas karaokê + camada de SFX), derivado do vídeo papa-bolinhas-v1.
- `tools/validate-deliverable.mjs`: validador. Tem que passar antes de entregar.

## Fluxo por vídeo
1. **Produto**: pesquisar o que vende e converte no TikTok Shop BR agora (TokConnect, TokDataPRO, MinerX, Nolyn, Kalodata/FastMoss públicos; Shopee/ML/Amazon como apoio). Escolher só produto com antes/depois em uso mostrável com mídia real. Registrar nome exato, preço, URLs.
2. **Mídia real**: baixar fotos/vídeos do anúncio (Amazon BR costuma funcionar com curl e UA de navegador, tentando de novo se der captcha; Shopee via `down-br.img.susercontent.com/file/<id>`), recortar textos/selos com ffmpeg, guardar originais em `assets/product/raw/` e as URLs em `research/sources.txt`.
3. **Roteiro** (~110–120 palavras ≈ 42 s com Will eleven_v4): dor → agitação → descoberta → antes/depois → objeção → âncora → CTA com o `cartCta`.
4. **Voz**: ElevenLabs `creativeGenerateSpeech` (Will `CstacWqMhJQlnfLPxRG4`, eleven_v4 com audio tags, generations_count 1) → loudnorm -16 LUFS → `hyperframes transcribe` (parakeet, já instalado) para gerar as legendas palavra a palavra.
5. **Montagem**: copiar `templates/hyperframes-starter/` para `/workspace/tiktok-shop-videos/<slug>/project/`, trocar imagens, textos e tempos das cenas pelos tempos do transcript; SFX nos pontos do `SFX_STANDARD.md`.
6. **QA**: `hyperframes check` sem erros, depois `hyperframes snapshot --at ...` olhando gancho, antes/depois e CTA.
7. **Render**: `node /workspace/hyperframes-launcher/skills/hyperframes/scripts/plugin-cli.mjs --cli-version 0.10.40 render --quality delivery`; master a -14 LUFS (loudnorm 2 passes) → `video.mp4`; `video-web.mp4` CRF 22; capa em HyperFrames → `cover.jpg`.
8. **Entrega**: `deliverable.json` + `node tools/validate-deliverable.mjs /workspace/tiktok-shop-videos/<slug>` = PASSOU.

## Referência
- Primeiro vídeo nesse padrão: `/workspace/tiktok-shop-videos/papa-bolinhas-v1/`.
- Versão anterior: `/workspace/tiktok-shop-hyperframes-v3/` (LEARNING_LOG.md).

## Fluxo 3D (atual, obrigatório)
1. Produto e mídia real (igual antes). 2. Roteiro na estrutura do FORMATO_3D_PADRAO (~140–160 palavras). 3. Voz **Will `CstacWqMhJQlnfLPxRG4` + eleven_v4** (padrão permanente desde 14/12/2026; boas práticas em FORMATO_3D_PADRAO › Áudio) → atempo 1.05 → loudnorm -16 → `hyperframes transcribe`. 4. `timeline.json` com cortes a cada 2–3 s. 5. Cenas no Blender (copiar `templates/blender-3d-explainer`). 6. `compose.py audio | video | cover`. 7. QA (frames a cada 2 s + comparação com a referência) e validador.
O fluxo HyperFrames acima fica só como legado.
- **Render na nuvem (GPU, Runpod 4090)**: `runpod/README.md` — um comando por vídeo: `python3 runpod/render_on_runpod.py /workspace/tiktok-shop-videos/<slug>` (1080x1920, OptiX, pod sempre terminado; exige `RUNPOD_API_KEY`; `--dry-run` mostra o plano sem gastar). Os frames voltam para `<projeto>/frames/` e o compose/som seguem iguais.

## Som v2 (adicionado em 14/12/2026)
- Regras completas: `SFX_STANDARD.md` › "SFX v2". Ferramentas: `tools/sfx-search.mjs` (Openverse, licenças CC0/PDM/BY), `tools/sfx-place.py` (timeline → efeitos no frame, sidechain, stems + mix -14 LUFS), `tools/audio-qa.py critique` (gate de escuta obrigatório). Reais de terceiros em `vendor/`: earshot (MIT, em `audio-venv`) e Clipwing real-sfx (skill clonada).
- Passo extra no fluxo, depois do master: montar/gerar `plan.json` com `sfx-place.py`, rodar `audio-qa.py critique` e só então validar. `qa-tests/papa-bolinhas-v1/` tem exemplos (timeline importada, timeline v2, relatórios).

## Som v3 — densidade (adicionado em 14/12/2026)
- Todo evento visual de movimento/aparição (zoom-in/out, câmera, escala ↑/↓, surge/some, pop-up, legenda, corte, giro, slide, contador, golpe, impacto, partículas, textura) tem o PRÓPRIO efeito no frame exato. Regras, mapa evento→som e limites: `SFX_STANDARD.md` › "SFX v3 — densidade". Obrigatório no formato 3D (`sfxProfile: "padrao-v3"`, `sfxPlan`).
- Fluxo: script de cenas exporta `visualEvents` → render sem áudio → `tools/motion-scan.py` → `tools/sfx-place.py --motion-events` → `tools/audio-qa.py critique --video` → `validate-deliverable.mjs`. Teste ponta a ponta em `qa-tests/sfx-v3/run.sh`.
