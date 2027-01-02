---
name: blender-3d-director
description: >-
  Dirige, escreve e revisa cenas 3D no Blender para historinhas originais do tiktok-shop-factory.
  Garante reuso da biblioteca paramétrica library/3d/, massinha original limpa, colorida e macia,
  todos os sub-componentes animados (olhos, boca, sobrancelhas, mãos, respiração), câmera viva,
  easter eggs sutis de meme BR, produto apenas em imagens oficiais originais do produto exato (nunca vídeo de terceiro/vendedor no 3D) e auditoria pré-render.
---

> **Desde 29/12/2026 (22:46 BRT):** toda produção padrão é **100% 3D** contando **historinhas originais** (`contracts/story.json`) montadas com `library/3d/` (`tsf/library3d.py`). `tapete-gelado-cachorro-3d-v1` é a régua mínima de qualidade técnica.
> **Banimento permanente:** nada de bonecos 3D prontos/stock rigados (`man-rigged.glb`, `human-muscles-rigged.glb`, Grab3D), nada do boneco procedural antigo (`lib/blender/character3d.py`) e nada de humano de blocos (`AGENTS.md` › 2.2).
> **Atualização 30/12/2026 15:21 BRT:** o bonequinho simples de massinha voltou como elenco padrão via `char_clay_bonequinho_v1`. `character_v2` continua proibido.

# Diretor de Cenas 3D — Historinhas + Biblioteca

Antes de escrever qualquer cena no Blender, leia `work/<slug>/contracts/story.json` e consulte `library/3d/registry.json` via `tsf/library3d.py`.

Leia sob demanda:
- Catálogo e API: [component_catalog.md](./references/component_catalog.md)
- Rubrica de acabamento: [shot_craft_rubric.md](./references/shot_craft_rubric.md)

## 1. Montagem pela Biblioteca (`library/3d/`)
- Use `compose_spec` e `build_in_blender` de `tsf/library3d.py` para carregar cenários, props, materiais, personagens e animações já existentes.
- Varie combinações de cabelo, barba, sobrancelhas, roupas, acessórios, cores e iluminação para cada personagem ter **identidade própria** e nunca parecer clone do vídeo anterior.
- Se uma peça não existe, crie-a de forma modular e parametrizada na categoria certa de `library/3d/` (use a skill `blender-component-library`).

## 2. Atuação natural, contida e planejada (`contracts/acting-map.json`)
- Todo personagem em cena é uma **união de sub-componentes animáveis**: olhos com catchlight + piscada a cada 2,5–4 s, pálpebras, sobrancelhas reagindo às falas, boca/visemas sincronizados com o áudio, cabeça com micro-movimento (`idle`), respiração no torso e gestos de mãos/braços.
- Props de cena também precisam ter vida quando relevantes (ventilador girando, vapor/ondas subindo, brilho pulsando, reflexo de luz).
- Todo movimento relevante emite marcação `EV`/`EVF` para sincronizar o SFX.

## 3. Materiais e iluminação
- **Visual dos bonequinhos (prioridade):** Massinha original, limpa, colorida, fosca e macia (`clay3d.clay`), como em `corda-pular-3d-v1` e no Kokeshi. Preserve os materiais do componente: não aplique texturas realistas, micro-relevo ou `cinematic_craft_v1` nos bonequinhos. Use `setup_bonequinho_scene()` de `clay_bonequinho_v1` (Cycles, cor `Standard`, luz de estúdio macia original e cenário colorido), variando as cores e os objetos do cenário. Outros cenários e objetos podem ter texturas discretas, sem mudar esse visual.
- Mantenha o cenário preenchido e colorido (zero fundo vazio).

## 4. Easter eggs sutis de meme BR
- Integre o(s) detalhe(s) planejado(s) em `story.json > memeEasterEggs` de forma orgânica na cena (ex.: estampa discreta `67` na camiseta, adesivo `farmando aura` na caneca ou pôster ao fundo).
- O detalhe nunca rouba o foco do produto nem da narração e **nunca** usa duplo sentido ou insinuação sexual.

## 5. Produto real: PROIBIDO recriar ou modelar em código (AGENTS.md › 2.1)
- Nunca modele o produto no Blender e nunca invente peças internas dele.
- Em toda cena 3D e na capa `s_cover()`, o produto entra exclusivamente via foto/vídeo original real (`mat_real_product_card_v1` / `assets/cutout/` de múltiplas fontes reais).

## 6. Câmera, ritmo e pré-render
- Câmera sempre em movimento suave ou dinâmico a 30 fps (TRACK_TO, órbita, push-in, whip-pan rítmico nos cortes a cada 2–3 s).
- Capa dedicada em `s_cover()`: título fora do rosto, foto real do produto em destaque.
- Rode `python3 tools/audit-3d-scene.py` e inspecione frames `--test` antes do render no RunPod.

## Atuação de corpo inteiro e zero flutuação
- Personagens devem ser atraentes, claramente distintos e atuar com o corpo inteiro (cabeça, tronco, ombros, braços, mãos, olhar, reações do ouvinte — nunca só lip-sync).
- Valide todas as cenas com `tools/check-3d-acting-and-grounding.py` antes do render final e passe pelo `/watch` (`skills/watch/scripts/watch_local.py`) ao final.

## Benchmark de Craft Visual (`DhahZh3h7YT`)
- Nas cenas com bonequinhos, mantenha a massinha e a iluminação originais; não aplique `mat_cinematic_craft_v1` nem texturas realistas nos bonequinhos.
- Enquadramento limpo sem cortar personagens nas bordas, cabelo fora do rosto, anatomia coesa e zero retângulos de produto colados sobre corpos.

## Humanos de estúdio (`char_studio_human_v1`)
 _(Superado em 30/12/2026 15:21 BRT: o padrão são os bonequinhos simples de massinha, `char_clay_bonequinho_v1`; Snow/Rain, Rocketbox e `character_v2` continuam fora. Ver `AGENTS.md` › 2.0.4.)_
- Para personagens humanos, prefira rigs profissionais de estúdio com controles faciais (Blender Studio Snow v4 e Rain v3, CC-BY 4.0 via `library/3d/characters/fetch_studio_rigs.py`), customizando cores/roupas/cabelo por código. Mantenha banidos apenas `character3d.py`, `character_v2.py`, `man-rigged.glb`, `human-muscles-rigged.glb` e Grab3D.

## Padrão de Atuação Natural, Etapa Isolada (`acting-map.json`), Lip-Sync e Áudio Limpo (30/12/2026)
 _(Superado em 30/12/2026 15:21 BRT: o padrão são os bonequinhos simples de massinha, `char_clay_bonequinho_v1`; Snow/Rain, Rocketbox e `character_v2` continuam fora. Ver `AGENTS.md` › 2.0.4.)_
- **Etapa isolada obrigatória antes do Blender:** gere e valide `work/<slug>/contracts/acting-map.json` (`tools/validate-acting-map.py`) em contexto limpo recebendo apenas roteiro, personagens e staging. Mapeie emoção, intenção, olhar, rosto, cabeça, torso, braços, mãos, timing e motivação de **todos** os personagens (falante e ouvintes).
- **Corpo/braços (`library/3d/animations/mocap_retarget_v1.py`):** execute `apply_acting_map_body()`. Falante faz 1–2 gestos claros nas ênfases com *ease-in/out* e volta ao repouso; ouvinte fica calmo (braços em repouso, respiração sutil e reações motivadas de rosto/cabeça). Holds são permitidos. Limites articulares rígidos (pulsos `±0.42 rad`), zero *finger-wave*, zero clipes de briga em loop.
- **Rosto/boca/olhar (`library/3d/animations/facial_acting_v1.py`):** execute `apply_acting_map_face()`. Visemas pt-BR distintos (menos abertura excessiva de queixo, RMS suavizado), `LIMIT_ROTATION` local obrigatório em `DEF-Eye.L/R` (zero olho virado mostrando só o branco), alvo de olhar no cone frontal e piscadas naturais.
- **Áudio:** proibido risadas ElevenLabs (`[laughs]`, `haha`/`kkk`, "rindo"/"risinho"); valide com `tools/clean-narration-audio.py --check-script` e limpe silêncios somente com `tools/clean-narration-audio.py`.
- **Cenário e Grounding:** proibido partículas brancas sem contexto em interiores; espaçamento `>= 0.85m` entre personagens e `ground_character_feet()` para pés sempre apoiados no chão.
- **QA:** `tools/check-3d-acting-and-grounding.py --acting-map ...` permite *holds* e impõe tetos superiores contra convulsão/jitter, ouvinte agitado, pulso torcido (`> 65°`), olho virado (`> 32°`) e pés afundados (`z < -0.025m`).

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
