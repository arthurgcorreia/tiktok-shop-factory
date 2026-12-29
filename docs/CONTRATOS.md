# Contratos entre o CLI e o agente

Quatro estágios precisam de julgamento criativo e **não são automatizados de mentira**: o CLI escreve um modelo, para (exit code **3**, status `waiting_agent`) e espera o agente preencher. Depois de preencher, rode o mesmo estágio (ou `factory run <slug>`) — o CLI valida e segue.

| Estágio | Arquivo a preencher | Brief | Validação |
|---|---|---|---|
| blueprint | `work/<slug>/contracts/reference-blueprint.json` | `contracts/BRIEF_blueprint.md` | `tsf/blueprint.py: validate_blueprint` |
| research | `work/<slug>/contracts/research.json` | `contracts/BRIEF_research.md` | `tsf/contracts.py: validate_research` |
| script | `work/<slug>/contracts/script.json` | `contracts/BRIEF_script.md` | `tsf/contracts.py: validate_script` |
| blender | `work/<slug>/blender/<slug_com_underscore>_3d.py` | `contracts/BRIEF_blender.md` | todos os `def sNN()` existem e nenhum `TODO_AGENT` sobrou |

Regras comuns: troque `"status": "draft"` por `"ready"`; não deixe nenhum `<PREENCHER ...>`; só dados reais.

## research.json
| Campo | Regra |
|---|---|
| `productName` | nome EXATO do produto no TikTok Shop BR (produção e QA; o app de postagem não mostra mais esse campo) |
| `productId`, `tiktokShopUrl` | id/URL do produto (pré-preenchidos pela âncora do vídeo de referência, quando a página expõe) |
| `referenceUrl` | link real do vídeo de referência no TikTok (`vt.tiktok.com`, `vm.tiktok.com` ou `tiktok.com/@…/video/…`). Obrigatório desde 26/12/2026: o Arthur abre esse vídeo para adicionar o produto pela cesta amarela. YouTube, página de produto ou link inventado reprova. Vídeo original também exige esse link. |
| `audioUrl` | opcional desde 28/12/2026. Link do som/áudio reutilizado no TikTok (`/music/…`, atalho `vt`/`vm`/`t`, ou o vídeo de onde o som sai). Omita se o vídeo não usa som reutilizado. YouTube, Spotify ou URL inventada reprova. |
| `audioLabel` | opcional. Nome do som, só junto com `audioUrl`. |
| `searchTerm` + `searchTermEvidence` | opcional e legado. Entrega nova não exige e não usa Creator Search Insights. Card antigo com o campo continua válido. |
| `soldCount` | `null` ou `{value, text: "+X mil vendidos", window, sourceUrl, checkedAt}` — **sem fonte = null** |
| `soldCountNote`, `priceRange`, `whyProduct`, `trend` | texto com fontes (TokConnect, FastMoss, Kalodata, Shopee/ML como apoio) |
| `photos`, `cutouts` | fotos reais em `assets/product/raw/` (com `sourceUrl`) e recortes PNG transparentes em `assets/cutout/`, sem texto de marketplace |
| `variationOf` | slug do vídeo anterior do mesmo produto (vários vídeos por produto são desejáveis) |

## script.json
| Campo | Regra |
|---|---|
| `voiceText` | 140–170 palavras, audio tags do V4, números por extenso, contém o CTA falado. Desde 18/12/2026 a abertura é livre e segue o padrão do que já deu certo (o vídeo que viralizou, `corda-pular-3d-v1`, abre com "Como funciona uma corda de pular com rolamento?"): nenhuma abertura é proibida nem obrigatória, salvo a frase fixa "Eu sei que você..." em entrega nova. Consulte `analytics/GANCHOS.md` para não repetir ganchos já usados. Isso vale para roteiros de qualquer data quanto à liberdade de abertura. O campo `painPoint` não é mais exigido. |
| `voiceSegments` | **Obrigatório em roteiro com `createdAt` ≥ 2026-12-28**, mesmo com uma voz. Lista de `{speaker, role, voiceId, voiceName, text, emotion, intonation, emphasis, pauseAfterMs}`. 1, 2 ou 3 vozes distintas. Will só quando a referência não pedir outro narrador. Nunca vozes rejeitadas. O texto falado concatenado precisa bater com `voiceText`. |
| `narrationPlan` | Obrigatório desde 28/12/2026, antes do áudio: `{voiceCount, cast[], lines[], copyNotes}`. Falas divididas por cena. |
| `referenceReplication` | Obrigatório desde 28/12/2026: o que foi copiado da referência (hook, visualStyle, characters, sets, palette, framing, camera, cuts, transitions, captions, narrative, voices, sound). |
| `caption` | ≤ ~100 caracteres + 1–5 hashtags: exatamente 1 `#tiktokshopbrasil` + tags grandes/ativas do nicho (≥ 50 mil posts, nunca < 15 mil), nunca `#fyp/#viral/#foryou` |
| `hashtagCounts` | mapa `{"#tag": <stats.videoCount>}` com o volume real conferido no endpoint público do TikTok (`tools/check-hashtags.py`); obrigatório a partir de `2026-12-15` e copiado para `deliverable.json` |
| `cartCta` | CAIXA ALTA + " AQUI", ≤ 30, sem cor/carrinho/botão |
| `spokenCta` | "... toca em <produto> aqui embaixo" (usa o nome do cartCta) |
| `commentQuestion` | termina com "?" |
| `socialProofText` / `socialProofUnavailable` | "+X mil vendidos" só se `research.soldCount` tem fonte; senão `null` + `true` |
| `title` | 2 linhas do título do gancho. Frase curta da cena (ex.: ["seu sofá", "mente"]). Desde 18/12/2026 não há título proibido nem obrigatório. |
| `shots[]` | `{id: "sNN", kind, startWord, desc, innerCuts?}` — `startWord` = 1–3 palavras da fala onde o shot começa; ~18–24 shots (troca a cada 2–3 s). `kind` ∈ hook, problem, mechanism, satisfying, myth, wrong, tip, product, proof, howto, cta, other (precisa ter hook, mechanism, satisfying, myth, wrong, product, cta) |
| `editFormat` | `reference` (padrão: replica a referência), `drop-aura` (desfecho no drop) ou `surprise-reveal` (vídeo de surpresa). Desde 28/12/2026. No `drop-aura`: somente música, `audio.mode` = `music-only`, `beatMap` e `auraTimeline` no `deliverable.json`; texto central adaptado ao público (`AGENTS.md` › 2.5). |
| `audioUrl` / `audioLabel` | opcionais; o mesmo contrato do research. Copiados para `deliverable.json` e `card.json`. |
| `productShotId` | primeiro shot com a foto ou o vídeo real do produto. No explicador o CLI exige 65–85%. Em `drop-aura` / `surprise-reveal` o produto entra no drop/virada (28–88%). |
| `pills[]` | `{text, style (white/blue/red/yellow/green/orange), emoji, slot S1/S2 ou [x,y], at (palavra da fala) ou t0, dur?}`; a pílula com o texto do `cartCta` fica até o fim |
| `icons[]` | `{emoji, at ou t0, dur, pos [x,y], cross?, check?}` |
| `arrowAt` | palavra onde a seta pro carrinho começa (padrão "toca") |
| `captionFixes`, `captionSkip` | correções de palavras na legenda (ex.: {"VAP": "wap"}) e palavras a não mostrar |
| `cover` | `{atShot ou t, titleLines, pill, notes}` — capa dedicada (`docs/CAPA_PADRAO.md`): composição própria, área segura 9:16, texto fora do rosto. `notes` obrigatório em roteiro com `createdAt` ≥ 2026-12-20. |
| `checks` | os itens do `docs/PRE_RENDER_CHECKLIST.md`, cada um `{ok: true, note: "onde acontece"}` — atestado honesto do agente |
| `retentionFixes` | lista de frases dizendo como este vídeo corrige os momentos fracos de `analytics/LEARNINGS.md` (gancho / primeiro frame em primeiro lugar). Obrigatório nas notas quando `createdAt` ≥ 2026-12-17 e já existe aprendizado; entrega antiga passa sem esse campo |

Exemplo real válido: `tests/fixtures/extratora-wap-3d-v1/script.json` (reproduz o vídeo aprovado; o teste confere que a timeline gerada bate com a feita à mão).

## Script de cenas (blender)
Gerado por `factory blender` de `templates/blender-3d-explainer/scenes_template.py` com um `def sNN()` por shot. Interface fixa (não mudar): `blender -b -P <arquivo> -- <shot> [--range A B] [--samples N] [--threads N] [--res WxH] [--test F] [--events-only] [--device GPU]`. Grava `frames/<shot>/f_NNNN.png` e `blender/events/<shot>.json`.

## sfx_adjust.json (opcional)
Ajuste fino depois de ouvir/rodar o audio-qa: lista de `{"t": 6.17, "type": "transition", "levelDb": -1, "shift": 0, "file": "transition/x.wav", "add": false}`. Rode `factory sfx <slug>`, `mix` e `qa` de novo.

## Arquivos gerados automaticamente (não editar à mão)
`timeline.json` (shots/cortes a partir das palavras da voz), `scene-plan.json` (o que a retenção mapeia), `overlay.json` (tempos de título/pílulas/ícones/seta/capa), `audio/tx/transcript.json` (alinhamento da ElevenLabs), `audio/sfx_timeline.json`, `audio/out/plan.json`, `deliverable.json` (inclui `referenceUrl` e, se houver, `audioUrl`/`audioLabel`), `app/card.json` (legenda, capa, vídeo, `referenceUrl` e, se houver, `audioUrl`/`audioLabel`). O empacotador `scripts/build_deliveries_index.py` copia esses campos opcionais para `deliveries/index.json`. Entrega antiga sem `audioUrl` continua válida.
