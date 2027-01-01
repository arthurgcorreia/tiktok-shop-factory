# Checklist obrigatório antes de renderizar (fixo)

Formato principal: `FORMATO_3D_PADRAO.md` (explicador 3D "como funciona"). Ao final, `node tools/validate-deliverable.mjs <pasta>` tem que PASSAR.

## Conteúdo (prerenderChecks no deliverable.json, todos true com honestidade)
1. `followsReferenceConstruction` (desde 28/12/2026): o vídeo replica o blueprint da referência. Entrega antiga ainda usa `format3dExplainer` / `format2dLego`.
2. `hookHowItWorks2s`: nos 2 primeiros segundos, abertura que prende a atenção. Desde 18/12/2026 (pedido do Arthur): siga o padrão do que já deu certo (o vídeo que viralizou, `corda-pular-3d-v1`, é informativo e de curiosidade) e a referência do vídeo; quanto menos parecer anúncio, melhor; sem frase fixa. Não há frase fixa nem abertura obrigatória, e "Como funciona...?" é permitido (foi a abertura do vídeo que viralizou), sem ser obrigatório. A exigência de ferida emocional em 2ª pessoa e de `painPoint` foi revogada. Confira `analytics/GANCHOS.md` para não repetir ganchos já usados.
3. `crossSectionMechanism`: mecanismo mostrado em corte transversal na anatomia, no efeito ou no fenômeno — nunca cortando/abrindo o produto nem inventando peças internas dele.
4. `satisfyingResult`: momento satisfatório (corte, sucção, enchendo…).
5. `mythBusting`: mito derrubado.
6. `wrongWayCompared`: jeito errado comparado.
7. `realProductCutoutLate`: produto real (foto recortada ou vídeo original, sem texto de marketplace) só a partir de ~70–75% do vídeo no explicador. Nos formatos `drop-aura` e `surprise-reveal`, o produto entra no drop/virada, ainda só em mídia original.
7a. **PROIBIDO recriar ou modelar o produto em código (desde 24/12/2026, 08:42 BRT, pedido do Arthur; 2D e 3D):** nenhuma aparição do produto (vídeo ou `cover.jpg`) é desenho/modelo feito em código (SVG/HTML/Canvas/HyperFrames ou Blender); sempre a foto original real. Nenhuma peça/mecanismo interno do produto que não existe no original. Corte transversal só na anatomia, efeito ou fenômeno. Motivo: restrição no TikTok por representação enganosa após um vídeo recriar um irrigador bucal em 3D com partes internas inexistentes. Ver `AGENTS.md` › 2.1.
8. `socialProof`: selo "+X mil vendidos".
9. `commentQuestion`: pergunta pra comentar no fim.
10. `visualChangeEvery3s`: troca de visual a cada 2–3 s; no 3D, legendas karaoke de 1–3 palavras com a palavra atual em amarelo.
11. `noAiImageVideo`: zero imagem/vídeo de IA.
12. `sfxLayerStandard`: camada `padrao-v1` aplicada. **Exceção Aura Drop (`drop-aura`):** somente o phonk famoso, sem efeitos sonoros, narração ou voz; cortes e efeitos visuais nas batidas; um único texto central adaptado ao público do produto. Use `tools/aura-drop-edit.py`. Veja `AGENTS.md` › 2.5. Esta instrução de SFX continua valendo para os outros formatos. No Aura Drop, marque `musicOnlyBeatSync` no lugar de `sfxLayerStandard`.
13. `cartCtaFormat` / `maxFiveHashtags` (≤ 5 tags: exatamente 1 `#tiktokshopbrasil` + tags grandes/ativas do nicho ≥ 50 mil posts, nunca < 15 mil, sem `#fyp/#viral/#foryou`, conferidas via `stats.videoCount` com `tools/check-hashtags.py` e gravadas em `hashtagCounts`) / `coverDeliverable`.
14. `relatableCharacter` (desde 14/12/2026): personagem clay vivendo a dor exata do espectador logo depois do gancho e resolvido no fim (ver FORMATO_3D_PADRAO › Personagem identificável). No 3D, use o kit `clay_actor3d` (proibido `character3d`, stock/rigado e humano de blocos).
15. `retentionLearnings` (desde 16/12/2026, obrigatório em toda produção): antes de research, roteiro e cenas, ler `analytics/LEARNINGS.md` e `analytics/BASELINE.md`. O CLI cola a seção **O que a retenção mostrou** no brief. No catálogo lido no Studio em 16/12/2026, todo vídeo perde 30–64% no primeiro segundo e 8 de 9 já estão abaixo da metade aos 2 s. O gancho é o momento fraco nº 1.
    - Observação de retenção (16/12/2026), não fórmula: o primeiro frame em close estranho de uma coisa que a pessoa já tem e que está errada segurou bem. Papa-bolinhas (`s01`, tecido com bolinha) segurou 70% em 1 s e média de 9,3 s; extratora (macro da fibra suja) segurou 69%. Projetor v1 abre dentro da lente com o título "como funciona um mini projetor?" e ficou em 36% (média 2,6 s). Vitamina C ("Pele oleosa… olha o que esse kit faz") também 36% e média 1,7 s.
    - Exemplo publicado que segurou bem (não é modelo): "Agora eu sei por que a blusa faz bolinha". Vídeos que abriram com preço, oferta de Natal ("por menos do que você imagina") ou "kit" como assunto ficaram com retenção baixa, o que é um dado, não uma proibição.
    - Observação: nos vídeos que seguraram, o segundo 2 continuava no mesmo close. A escova elétrica ainda tem 67% em 1 s e cai para 29% em 2 s: o frame 1 sozinho não segura.
    - Observação: nos vídeos lidos, o personagem entrava depois do gancho (~3 s). Vitamina C está em 9% aos 3 s: o boneco não chega a ser visto.
    - Roteiro/deliverable com `createdAt` ≥ 2026-12-17: as notas (`checks`, `retentionFixes` ou `prerenderNotes`) precisam citar como este vídeo corrige cada momento recorrente (gancho: as palavras "gancho", "primeiro frame" ou "primeiro segundo"). Sem `analytics/learnings.json`, ou em entrega mais antiga, o validador não reprova.

## Som
ElevenLabs `eleven_v4`; Will só como narrador padrão quando a referência não pedir outra voz. Roteiro novo exige `narrationPlan` e `voiceSegments` com emoção, entonação, pausas e ênfases. Música ~23 dB sob a voz, mix -14 LUFS ±0,5, pico ≤ -1,5 dBTP.

## Arquivos
video.mp4 (H.264 High yuv420p 1080x1920, AAC, faststart, 45–60 s no explicador; 25–90 s em `drop-aura`/`surprise-reveal`) · video-web.mp4 ≤ 8 MB (CRF ~22) · cover.jpg 1080x1920 ≤ 300 KB (capa dedicada, `docs/CAPA_PADRAO.md`) · deliverable.json (productName exato e cartCta para produção/QA, caption ≤ 5 hashtags com exatamente 1 `#tiktokshopbrasil` e tags ≥ 50 mil posts, nunca < 15 mil, sem `#fyp/#viral/#foryou`, `hashtagCounts` com o `stats.videoCount` de cada tag, `referenceUrl` do vídeo de referência no TikTok, `audioUrl`/`audioLabel` opcionais se o som for do TikTok, `coverNotes` em entrega nova). Sem `searchTerm` obrigatório e sem Creator Search Insights.

Formato antigo (gancho de dor + antes/depois com fotos): só como referência histórica (papa-bolinhas-v1); não usar mais como estrutura principal.

## Som v2 (adicionado em 14/12/2026 — ver `SFX_STANDARD.md` › "SFX v2")
**Exceção Aura Drop (`drop-aura`):** somente o phonk famoso, sem efeitos sonoros, narração ou voz; cortes e efeitos visuais nas batidas; um único texto central adaptado ao público do produto. Use `tools/aura-drop-edit.py`. Veja `AGENTS.md` › 2.5. Esta instrução de SFX continua valendo para os outros formatos.
- `sfxTimelinePlaced`: efeitos colocados pela timeline com `tools/sfx-place.py` (ou projeto equivalente), no frame exato (0 frames de erro), sem corte seco, espaçamento ≥ 0,25 s, ≤ 6 efeitos por 10 s. Som novo só da biblioteca → Openverse (CC0/PDM/BY com atribuição) → `earshot forge` como último recurso.
- `audioQaPassed`: `tools/audio-qa.py critique` rodou no `video.mp4` final e **PASSOU**; `audioQaReport` aponta para o `report.json` com `"passed": true`.

## Som v3 — densidade (adicionado em 14/12/2026 — ver `SFX_STANDARD.md` › "SFX v3 — densidade"; obrigatório no formato 3D)
**Aura Drop:** não se aplica; use somente música e a montagem de `tools/aura-drop-edit.py`.
- `sfxProfile` = `"padrao-v3"` no deliverable.json (o validador reprova 3d-explainer em padrao-v1/v2).
- **Todo evento visual de movimento ou aparição tem o PRÓPRIO efeito no frame exato**: zoom-in, zoom-out, câmera, escala ↑/↓, objeto/ícone/pílula/legenda que surge ou some, pop-up, transição/corte, rotação, slide, contador, golpe repetido, impacto, partículas, textura contínua. A lista completa é `visualEvents` na timeline (exportada do script de cenas) **mais** o que `tools/motion-scan.py` detecta no vídeo renderizado (`--motion-events`).
- `sfx-place.py` (v3) sai com erro se algum evento ficar sem efeito, se houver trecho > 3,5 s sem efeito, > 24 efeitos distintos em 10 s ou média < 4 por 10 s. Mínimo 0,10 s entre efeitos de tipos diferentes (camadas ok), 0,07 s entre ticks de um trem.
- `audio-qa.py critique` com `--video` (varre o movimento do vídeo): **0 movimentos sem efeito** entre −0,20 s e +0,10 s do início do movimento. No deliverable: `sfxPlan` (plan.json), `audioQaReport` com `"passed": true` e `coverage.missing = 0`.
- Mix sem poluir: whoosh/riser/impacto ~ -10/-11 dB sob a voz, pops -15 dB, ticks -17/-18 dB; conferir de ouvido os avisos de "não confirmado por correlação" (efeitos curtos).

## Feedback do Arthur em 01/01/2027 (AGENTS.md › 2.0.6)
- O Arthur descartou `lencol-colchaz-casal-3d-v2` e pediu para manter o padrão atual. Não use nem recrie os humanos detalhados Snow/Rain (`char_studio_human_v1`), outros rigs humanos detalhados com pele/tecidos PBR e atuação facial complexa, ou os humanos estilizados da v1 (`char_stylized_human_v1/v2`). Todo humano é o bonequinho simples, liso e arredondado de massinha `char_clay_bonequinho_v1`, com movimento suave e cenário claro e colorido. Histórias de casal e humor malicioso TikTok-safe continuam permitidos.
- Copie `contracts/story.json` e `contracts/acting-map.json` para a entrega nova. `tools/validate-story.py` e `tools/validate-delivery.py` bloqueiam o padrão rejeitado; confira também os frames na prévia e no `/watch`.
- Ao refazer um vídeo, mantenha o nome-base e incremente `-vN`; declare no `deliverable.json` novo `"replaces": ["<slug-anterior>"]`. Se o nome mudar, esse campo é obrigatório; use `"replaces": []` se for um vídeo independente.
- Depois de publicar e verificar a nova versão no app, rode obrigatoriamente `python scripts/retire_superseded.py --slug <nova-versão> --apply --attempts 6 --delay 10`. O script só retira as versões anteriores não postadas depois de conferir vídeo e capa no app. Não apague arquivos, não altere vídeos postados e não grave a retirada como feedback do Arthur.
