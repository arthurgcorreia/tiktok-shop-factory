---
name: tiktok-3d-producer
description: >-
  Produz de ponta a ponta um vídeo 3D TikTok Shop Brasil no padrão único 100% 3D (3 vídeos/dia):
  garimpo de produto viral (>10k curtidas verificadas), planejamento de historinha original identificável
  (contracts/story.json), reuso e evolução da biblioteca paramétrica library/3d/, roteiro
  multi-voz ElevenLabs eleven_v4, direção 3D com massinha original limpa e colorida e sub-componentes 100% animados,
  easter eggs sutis de meme BR, render econômico no RunPod, SFX em todo movimento, capa dedicada,
  QA completo e entrega no app PWA.
---

> **Desde 29/12/2026 (22:46 BRT):** toda geração padrão é **100% 3D no Blender**; desde **31/12/2026 (13:43 BRT)**, na meta de **3 vídeos por dia** no app. Os vídeos prontos ficam no app e o **Arthur posta sozinho**; **nunca poste automaticamente**. Paramos de copiar cena a cena a referência viral: contamos **historinhas originais identificáveis** (`contracts/story.json`) montadas com a **biblioteca de componentes 3D (`library/3d/`)**.
> **Banimento permanente:** nada de bonecos 3D prontos/stock rigados (Grab3D `man-rigged.glb`, `human-muscles-rigged.glb`), nada do boneco procedural antigo (`lib/blender/character3d.py`) e nada de humano de blocos (`AGENTS.md` › 2.2).
> **Atualização 30/12/2026 15:21 BRT:** o bonequinho simples de massinha voltou como elenco padrão via `char_clay_bonequinho_v1`. `character_v2` continua proibido.
> **Produto real:** PROIBIDO recriar ou modelar o produto em código; o produto entra apenas via fotos/vídeos originais reais de múltiplas fontes (`AGENTS.md` › 2.1).

# Produtor Ponta a Ponta — Vídeo 3D TikTok Shop BR (Historinhas + Biblioteca)

Siga esta ordem exata (sem pular etapas). Ative em conjunto:
- `tiktok-3d-storyteller` (para criar `contracts/story.json` e o roteiro multi-voz)
- `blender-component-library` (para mapear, reutilizar e expandir `library/3d/`)
- `blender-3d-director` (para direção de cena, massinha original, câmera e animação)

## 1. Preparar worktree e fila
1. `git fetch origin` e crie um worktree isolado (`git worktree add .worktrees/producao-<slug> -b agente/producao/<slug> origin/main`).
2. Leia `AGENTS.md`, `docs/FORMATO_3D_PADRAO.md`, `library/3d/README.md`, `analytics/LEARNINGS.md`, `analytics/BASELINE.md` e `analytics/GANCHOS.md`.
3. Adicione/assuma o item na fila (`factory queue add` + `factory queue claim --worker <agente>`) e envie `heartbeat` durante etapas longas.

## 2. Escolha de produto comprovado (carrinho laranja do TikTok Shop, mais de 10.000 curtidas verificadas e animação 3D ou 2D) e mídia real
1. Garimpo ou link do Arthur: confira as **curtidas verificadas > 10.000** (`scripts/garimpo_videos_ia.py --min-likes 10000 --prefer-format 3d`, ou `--check-url <link>`). **Toda referência** precisa ter o **carrinho laranja do TikTok Shop**, **mais de 10.000 curtidas verificadas** e ser **animação 3D ou 2D** como as nossas (bonequinhos de massinha, objetos com rosto, closes explicativos ou infográficos animados). **Descarte vídeos com pessoas reais filmadas.** Views são apenas informativas. Use a referência **apenas** para escolher o produto e entender a dor do público, **não** para copiar as cenas.
2. Rode `factory analyze "<link>" --slug <slug>` para coletar metadados e `referenceUrl`.
3. Colete **≥ 2 fontes reais** de fotos/vídeos do produto exato (sem selos de marketplace), recorte o fundo com método clássico (GrabCut/OpenCV, **zero IA generativa**) em `assets/cutout/` e inspecione visualmente.
4. Preencha `contracts/research.json` com fontes reais (`soldCount: null` se não houver fonte real verificada) e valide com `factory research <slug>`.

## 3. Historinha original e mapa de componentes (`contracts/story.json`)
1. Ative `tiktok-3d-storyteller` e preencha `work/<slug>/contracts/story.json` (`templates/contracts/BRIEF_story.md`):
   - Situação cotidiana universal (*"caraca, isso acontece comigo"*).
   - Personagens com personalidade própria e **sub-componentes 100% animados** (olhos, piscada, boca/visemas, sobrancelhas, mãos, respiração).
   - Beats com câmera viva, SFX em cada movimento e entrada do **produto real** como solução.
   - **1+ easter egg sutil de meme BR** (ex.: estampa `67` / `six seven`, caneca `farmando aura`), sempre discreto e com **malícia leve e humor sugestivo permitidos dentro do limite TikTok-safe (adultos vestidos, zero nudez ou sexo explícito)**.
   - `componentMap` separando `reused` (IDs de `library/3d/registry.json`) e `created` (peças novas com ≥ 2 variantes).
   - `texturesAndLighting` com `noFlatPlastic: true`.
2. Valide com `python3 tools/validate-story.py work/<slug>/contracts/story.json`.

## 4. Reutilizar e evoluir a biblioteca 3D (`library/3d/`)
1. Ative `blender-component-library`: consulte `tsf/library3d.py`, monte o plano com `compose_spec`.
2. Para cada item em `componentMap.created`, crie o módulo paramétrico em `library/3d/<categoria>/`, adicione **≥ 2 variantes nomeadas** em `library/3d/registry.json`, gere miniatura em `library/3d/previews/<id>.png` e valide com `python3 tools/validate-3d-library.py`.

## 5. Roteiro multi-voz, hashtags e áudio V4
1. Alvo: 45–60 s (~135–160 palavras), ~18–22 shots (troca visual a cada 2–3 s), produto real como virada/solução.
2. Gancho 0–2 s direto na situação da historinha, sem cara de anúncio, sem repetir `analytics/GANCHOS.md` e **sem** `"Eu sei que você..."`.
3. Preencha `narrationPlan` e `voiceSegments` (1–3 vozes, emoção, entonação, pausas, ênfases) e valide hashtags (1 `#tiktokshopbrasil` + até 4 tags ≥ 50k posts): `python3 tools/check-hashtags.py --from work/<slug>/contracts/script.json --write`.
4. Valide `factory script <slug>` e gere áudio com `factory voice <slug>` (ElevenLabs `eleven_v4`).

## 6. Direção 3D, auditoria e render econômico
1. Ative `blender-3d-director` para montar `sNN()` + `s_cover()` usando `tsf/library3d.py`, massinha original limpa, colorida e macia com a iluminação original (`setup_bonequinho_scene()`), câmera viva a 30 fps e todos os sub-componentes animados.
2. Rode `factory blender <slug>` e `python3 tools/audit-3d-scene.py work/<slug>/blender/<slug_underscore>_3d.py`.
3. Renderize frames `--test` nos shots-chave e `s_cover:1`, inspecione visualmente e corrija antes do render completo.
4. Render completo: Grok Bot usa RunPod GPU econômica (`--backend runpod`, RTX 3070 primeiro, Community Cloud primeiro, **encerrar pod ao terminar**); Antigravity usa `--backend local-cpu`. Configuração fixa: `720x1280`, `6` amostras, `OIDN`, `--existing skip`.

## 7. Mixagem (SFX + música), capa dedicada e QA
1. `factory compose <slug>`, `factory sfx <slug>` (SFX obrigatório em todo movimento/animação), `factory mix <slug>`.
2. Monte a capa dedicada `cover.jpg` (`1080x1920`, ≤ 300 KB) via `s_cover()`, produto só em foto original real, título fora do rosto, validada com `tools/validate-cover.py`.
3. Rode `factory qa <slug>`, `tools/video-qa.py`, `tools/validate-story.py` e `tools/validate-3d-library.py` até **exit 0**.

## 8. Entrega (ou revisão no chat)
1. Se o Arthur pediu revisão no chat antes do app, **não** dê push em `deliveries/<slug>/`.
2. Caso contrário: `factory deliver <slug>`, copie `deliveries/<slug>/` (`video-web.mp4` ≤ 8 MB, `cover.jpg` ≤ 300 KB, `card.json` com `referenceUrl` e `audioUrl` se aplicável, `deliverable.json`), registre o gancho em `analytics/GANCHOS.md` e `analytics/ganchos.json`, atualize `usedInVideos` em `library/3d/registry.json`, rode `scripts/run-guards.py` + testes, faça merge/push na `main` e `factory queue done`.

## Portão final obrigatório: `/watch`
- Rode `python3 skills/watch/scripts/watch_local.py work/<slug>/app/video-web.mp4 --out-dir work/<slug>/qa/watch --fps 0.6 --lang pt`, assista todos os frames + transcrição e grave `deliveries/<slug>/qa/watch-review.md` com `VEREDITO: APROVADO`.

## Humanos de estúdio (`char_studio_human_v1`)
 _(Superado em 30/12/2026 15:21 BRT: o padrão são os bonequinhos simples de massinha, `char_clay_bonequinho_v1`; Snow/Rain, Rocketbox e `character_v2` continuam fora. Ver `AGENTS.md` › 2.0.4.)_
- Para personagens humanos, prefira rigs profissionais de estúdio com controles faciais (Blender Studio Snow v4 e Rain v3, CC-BY 4.0 via `library/3d/characters/fetch_studio_rigs.py`), customizando cores/roupas/cabelo por código. Mantenha banidos apenas `character3d.py`, `character_v2.py`, `man-rigged.glb`, `human-muscles-rigged.glb` e Grab3D.

## Padrão de Atuação Natural, Etapa Isolada (`acting-map.json`), Lip-Sync e Áudio Limpo (30/12/2026)
 _(Superado em 30/12/2026 15:21 BRT: o padrão são os bonequinhos simples de massinha, `char_clay_bonequinho_v1`; Snow/Rain, Rocketbox e `character_v2` continuam fora. Ver `AGENTS.md` › 2.0.4.)_
- **Etapa isolada obrigatória antes de animar:** rode uma passada isolada (contexto limpo com apenas roteiro, personagens e staging) para gerar `work/<slug>/contracts/acting-map.json` e valide com `python3 tools/validate-acting-map.py`. Sem `acting-map.json` válido, a produção 3D é bloqueada.
- **Corpo/braços (`library/3d/animations/mocap_retarget_v1.py`):** execute `apply_acting_map_body()` a partir do mapa — atuação natural, contida e com propósito (falante gesticula só nas ênfases e volta ao repouso; ouvinte fica calmo com braços em repouso e reações sutis motivadas; holds permitidos; limites articulares de pulso).
- **Rosto/boca/olhar (`library/3d/animations/facial_acting_v1.py`):** execute `apply_acting_map_face()` — visemas pt-BR distintos, `LIMIT_ROTATION` local nos olhos (zero olho virado), olhar no cone frontal e sobrancelhas/pálpebras naturais.
- **Áudio:** proibido risadas ElevenLabs (`[laughs]`, `haha`/`kkk`, "rindo"/"risinho"); valide com `tools/clean-narration-audio.py --check-script` e limpe silêncios somente com `tools/clean-narration-audio.py`.
- **QA:** `tools/check-3d-acting-and-grounding.py --acting-map ...` bloqueia tanto estátua morta quanto convulsão/jitter, ouvinte agitado, pulso torcido (`> 65°`), olho virado (`> 32°`) e pés afundados.

## Atuação fluida nativa via Blender NLA (regra permanente — 30/12/2026)
 _(Superado em 30/12/2026 15:21 BRT: o padrão são os bonequinhos simples de massinha, `char_clay_bonequinho_v1`; Snow/Rain, Rocketbox e `character_v2` continuam fora. Ver `AGENTS.md` › 2.0.4.)_
- **CloudRig (Snow/Rain) com poses FK manuais está APOSENTADO** (gerava ombros travados e tronco rígido).
- Use personagens com esqueleto nativo de biblioteca profissional de mocap (**`char_rocketbox_native_v1`**, licença MIT) + **`anim_nla_native_acting_v1`** (Blender NLA com blends suaves) + **`anim_rhubarb_viseme_v1`** (Rhubarb Lip Sync -> visemas Oculus + ARKit), mantendo a etapa isolada de `contracts/acting-map.json`.
- Gate obrigatório: `tools/check-3d-acting-and-grounding.py` exige movimento real de clavículas (`>= 2.5°`) e coluna (`>= 1.2°`), suavidade sem jitter, e **prévia curta em movimento (~5–8 s)** antes do render completo na GPU.

## PADRÃO ATUAL: bonequinhos simples de massinha (desde 30/12/2026, 15:21 BRT)
- O Arthur decidiu voltar aos **bonequinhos simples de massinha** (`Usa os bonequinhos mesmo, que fica mais suave`). Isso substitui a regra das 14:40 (`sem humanos atuando`). Ver `AGENTS.md` › 2.0.4.
- Elenco padrão: `char_clay_bonequinho_v1` (`library/3d/characters/clay_bonequinho_v1.py`), com variantes de cabelo, barba, roupa, pele e cores, e movimentos suaves com easing (`anim_bonequinho_motions_v1`).
- `story.json`: `castFormat: "clay_bonequinhos"` (ou `mixed_bonequinhos`) e `subjectKind: "clay_bonequinho"` nos bonequinhos, usando `char_clay_bonequinho_v1`.
- Formato: narração conduzindo, curiosidade/explicação ou situação identificável, planos curtos misturando o bonequinho com closes 3D explicativos, movimento simples, suave e com propósito. Sem exigir lip-sync, mocap ou realismo Pixar.
- Continuam fora: Snow/Rain, Rocketbox, `man-rigged.glb`, `human-muscles-rigged.glb`, Grab3D, humanos de blocos, `character_v2` e os humanos estilizados reprovados do lençol v1.
- Mapa de atuação isolado e leve (`acting-map.json` v2.0), prévia curta antes do render completo e revisão final `/watch` continuam obrigatórios.

## Regra permanente de câmera (01/01/2027, 16:00 BRT)
- Todos os vídeos são obrigatoriamente **3D no Blender** (outros formatos aposentados).
- **Câmera nunca parada/travada:** cada beat em `contracts/acting-map.json` exige `camera` (`effect`, `target`, `tStart`, `tEnd`, `purpose`, `easing`), validado por `tools/validate-acting-map.py` e executado com `anim_camera_moves_v1` (`library/3d/animations/camera_moves_v1.py`). Efeitos elegantes e motivados (push-in, zoom punch, foco no personagem, pan/orbit/dolly-out/drift suave), nunca estáticos nem com tremor enjoativo.

## Feedback do Arthur em 01/01/2027 (AGENTS.md › 2.0.6)
- O Arthur descartou `lencol-colchaz-casal-3d-v2` e pediu para manter o padrão atual. Não use nem recrie os humanos detalhados Snow/Rain (`char_studio_human_v1`), outros rigs humanos detalhados com pele/tecidos PBR e atuação facial complexa, ou os humanos estilizados da v1 (`char_stylized_human_v1/v2`). Todo humano é o bonequinho simples, liso e arredondado de massinha `char_clay_bonequinho_v1`, com movimento suave e cenário claro e colorido. Histórias de casal e humor malicioso TikTok-safe continuam permitidos.
- Copie `contracts/story.json` e `contracts/acting-map.json` para a entrega nova. `tools/validate-story.py` e `tools/validate-delivery.py` bloqueiam o padrão rejeitado; confira também os frames na prévia e no `/watch`.
- Ao refazer um vídeo, mantenha o nome-base e incremente `-vN`; declare no `deliverable.json` novo `"replaces": ["<slug-anterior>"]`. Se o nome mudar, esse campo é obrigatório; use `"replaces": []` se for um vídeo independente.
- Depois de publicar e verificar a nova versão no app, rode obrigatoriamente `python scripts/retire_superseded.py --slug <nova-versão> --apply --attempts 6 --delay 10`. O script só retira as versões anteriores não postadas depois de conferir vídeo e capa no app. Não apague arquivos, não altere vídeos postados e não grave a retirada como feedback do Arthur.

## Feedback do Arthur em 01/01/2027, 22:42 BRT (AGENTS.md, seção 2.0.7)
- Sem repetição: não repita a mesma animação de um personagem (o clipe não pode recomeçar, como uma caminhada que volta ao início) e não repita o mesmo efeito de câmera em beats consecutivos ou próximos, nem como movimento recorrente. Cada ação do mapa declara clip. tools/validate-acting-map.py reprova o mesmo efeito a distância de 1 ou 2 beats, um efeito acima de 30% dos beats, menos de 5 efeitos distintos quando há 6 ou mais beats, e o mesmo clip seguido no mesmo personagem.
- CTA gritada: a CTA final é sempre um personagem gritando, mais alto, assustado ou desesperado, nunca o narrador calmo. Declare cta.delivery = "grito_desesperado" em story.json e script.json, com intensidade de grito e atuação assustada/desesperada. Sem risada.

### Regra 2.0.8 — Esqueleto em seres vivos e cobertura total da narração
- Todo ser vivo (bonequinhos, cachorros, animais, criaturas) exige `ARMATURE` com ossos e keyframes em `pose.bones` (use `char_clay_bonequinho_v1` e `char_clay_dog_rigged_v1`). Proibido animar ser vivo apenas por transformações rígidas de objeto.
- Toda ação, objeto ou situação citada na narração deve ser mostrada claramente na tela no beat correspondente (`beats[].shows` e `narrationCoverage[]` em `acting-map.json`).
