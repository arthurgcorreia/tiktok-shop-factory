# Checklist obrigatório antes de renderizar (fixo)

Formato principal: `FORMATO_3D_PADRAO.md` (explicador 3D "como funciona"). Ao final, `node tools/validate-deliverable.mjs <pasta>` tem que PASSAR.

## Conteúdo (prerenderChecks no deliverable.json, todos true com honestidade)
1. `format3dExplainer`: 3D feito à mão no Blender, estilo massinha, estrutura do FORMATO_3D_PADRAO, 45–60 s.
2. `hookHowItWorks2s`: nos 2 primeiros s, close 3D estranho + gancho no meio da cena (paradoxo concreto). Proibido abrir falando ou titulando "Como funciona X?", "Você sabe como funciona...?" ou "Você sabia...?" (desde 15/12/2026; roteiro com `createdAt` anterior ainda pode usar o título antigo).
3. `crossSectionMechanism`: mecanismo mostrado em corte transversal.
4. `satisfyingResult`: momento satisfatório (corte, sucção, enchendo…).
5. `mythBusting`: mito derrubado.
6. `wrongWayCompared`: jeito errado comparado.
7. `realProductCutoutLate`: produto real (foto recortada, sem texto de marketplace) só a partir de ~70–75% do vídeo.
8. `socialProof`: selo "+X mil vendidos".
9. `commentQuestion`: pergunta pra comentar no fim.
10. `visualChangeEvery3s`: troca de visual a cada 2–3 s; legendas de 1–2 palavras.
11. `noAiImageVideo`: zero imagem/vídeo de IA.
12. `sfxLayerStandard`: camada `padrao-v1` aplicada.
13. `cartCtaFormat` / `maxFiveHashtags` (≤ 5 tags: exatamente 1 `#tiktokshopbrasil` + tags grandes/ativas do nicho ≥ 50 mil posts, nunca < 15 mil, sem `#fyp/#viral/#foryou`, conferidas via `stats.videoCount` com `tools/check-hashtags.py` e gravadas em `hashtagCounts`) / `coverDeliverable`.
14. `relatableCharacter` (desde 14/12/2026): personagem de massinha vivendo a dor exata do espectador logo depois do gancho e resolvido no fim (ver FORMATO_3D_PADRAO › Personagem identificável).

## Som
Voz Will `CstacWqMhJQlnfLPxRG4` no eleven_v4 (padrão permanente desde 14/12/2026; `voice` no deliverable.json), música ~23 dB sob a voz, mix -14 LUFS ±0,5, pico ≤ -1,5 dBTP.

## Arquivos
video.mp4 (H.264 High yuv420p 1080x1920, AAC, faststart, 45–60 s) · video-web.mp4 ≤ 8 MB (CRF ~22) · cover.jpg 1080x1920 ≤ 300 KB · deliverable.json (productName exato, searchTerm + evidência, caption ≤ 5 hashtags com exatamente 1 `#tiktokshopbrasil` e tags ≥ 50 mil posts, nunca < 15 mil, sem `#fyp/#viral/#foryou`, `hashtagCounts` com o `stats.videoCount` de cada tag, cartCta "<PRODUTO> AQUI").

Formato antigo (gancho de dor + antes/depois com fotos): só como referência histórica (papa-bolinhas-v1); não usar mais como estrutura principal.

## Som v2 (adicionado em 14/12/2026 — ver `SFX_STANDARD.md` › "SFX v2")
- `sfxTimelinePlaced`: efeitos colocados pela timeline com `tools/sfx-place.py` (ou projeto equivalente), no frame exato (0 frames de erro), sem corte seco, espaçamento ≥ 0,25 s, ≤ 6 efeitos por 10 s. Som novo só da biblioteca → Openverse (CC0/PDM/BY com atribuição) → `earshot forge` como último recurso.
- `audioQaPassed`: `tools/audio-qa.py critique` rodou no `video.mp4` final e **PASSOU**; `audioQaReport` aponta para o `report.json` com `"passed": true`.

## Som v3 — densidade (adicionado em 14/12/2026 — ver `SFX_STANDARD.md` › "SFX v3 — densidade"; obrigatório no formato 3D)
- `sfxProfile` = `"padrao-v3"` no deliverable.json (o validador reprova 3d-explainer em padrao-v1/v2).
- **Todo evento visual de movimento ou aparição tem o PRÓPRIO efeito no frame exato**: zoom-in, zoom-out, câmera, escala ↑/↓, objeto/ícone/pílula/legenda que surge ou some, pop-up, transição/corte, rotação, slide, contador, golpe repetido, impacto, partículas, textura contínua. A lista completa é `visualEvents` na timeline (exportada do script de cenas) **mais** o que `tools/motion-scan.py` detecta no vídeo renderizado (`--motion-events`).
- `sfx-place.py` (v3) sai com erro se algum evento ficar sem efeito, se houver trecho > 3,5 s sem efeito, > 24 efeitos distintos em 10 s ou média < 4 por 10 s. Mínimo 0,10 s entre efeitos de tipos diferentes (camadas ok), 0,07 s entre ticks de um trem.
- `audio-qa.py critique` com `--video` (varre o movimento do vídeo): **0 movimentos sem efeito** entre −0,20 s e +0,10 s do início do movimento. No deliverable: `sfxPlan` (plan.json), `audioQaReport` com `"passed": true` e `coverage.missing = 0`.
- Mix sem poluir: whoosh/riser/impacto ~ -10/-11 dB sob a voz, pops -15 dB, ticks -17/-18 dB; conferir de ouvido os avisos de "não confirmado por correlação" (efeitos curtos).
