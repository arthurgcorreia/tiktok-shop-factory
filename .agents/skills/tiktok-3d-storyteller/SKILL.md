---
name: tiktok-3d-storyteller
description: >-
  Cria historinhas originais identificáveis (contracts/story.json) e roteiros multi-voz para
  vídeos 3D TikTok Shop Brasil. Transforma um produto viral comprovado (>=50k views) em uma
  situação cotidiana universal ("caraca, isso acontece comigo") com personagens com personalidade,
  entrada natural do produto real como solução e easter eggs sutis de meme BR malícia leve e humor sugestivo permitidos dentro do limite TikTok-safe (adultos vestidos, zero nudez ou sexo explícito).
---

# Roteirista de Historinhas 3D Originais (`tiktok-3d-storyteller`)

Use esta skill **sempre antes** de escrever o roteiro falado ou abrir o Blender no fluxo `/3d`.

## 1. Regra central: zero copia e cola
- A referência viral do TikTok (mínimo **50.000 views reais**) serve **apenas** para confirmar demanda do produto e entender a dor do público.
- **Nunca** copie o roteiro, as piadas ou a sequência de cenas da referência. Crie uma **historinha original** que qualquer brasileiro reconheça nos primeiros 2 segundos.

## 2. Como construir uma situação universal (*"caraca, isso acontece comigo"*)
1. Escolha um momento cotidiano real: acordar atrasado, calor insuportável, visita chegando de surpresa, treino em casa, reunião/encontro, rotina no banheiro, pet sofrendo no verão.
2. Dê **personalidade real** aos personagens (ex.: o amigo perfeccionista, o cara teimoso que sempre improvisa errado, a mãe prática, o pet dramático). Personalidade gera retenção e comentários.
3. Estruture os beats em `work/<slug>/contracts/story.json` (`templates/contracts/story.schema.json`):
   - `hook` (0–2 s): joga o espectador direto na ação/perrengue. Sem cara de comercial, sem frase fixa (proibido `"Eu sei que você..."`), consultando `analytics/GANCHOS.md`.
   - `setup` + `escalation`: o personagem tenta resolver do jeito errado que todo mundo faz e piora.
   - `turning_point` + `product_solution`: o **produto real** entra como a solução limpa e óbvia (`productRealMedia: true`, sempre em imagens oficiais originais do produto exato (nunca vídeo de terceiro/vendedor no 3D) de ≥ 2 fontes).
   - `payoff` + `cta`: resultado satisfatório na história + CTA leve para o carrinho laranja + pergunta que convida a comentar.

## 3. Easter eggs sutis de meme BR (atenção e comentários)
- Inclua **pelo menos 1 detalhe pequeno** em roupa, caneca, pôster, celular ou prop de fundo que quem repara comenta (ex.: estampa `67` / `six seven`, caneca `farmando aura`, gírias atuais da internet BR).
- Regras rígidas:
  - Discreto e bem-humorado — nunca vira o assunto principal do vídeo.
  - **malícia leve e humor sugestivo permitidos dentro do limite TikTok-safe (adultos vestidos, zero nudez ou sexo explícito)**, leve safadeza ou insinuação sexual (`noDoubleEntendre: true`).

## 4. Mapeamento obrigatório de componentes e sub-componentes
- Consulte `library/3d/registry.json` (`tsf/library3d.py`) e preencha `componentMap.reused` e `componentMap.created` (toda peça nova deve planejar **≥ 2 variantes**).
- Para cada personagem, liste `subComponents` com a animação concreta de olhos, piscada, boca/visemas, sobrancelhas, mãos e respiração.
- Para cada beat, liste `cameraMove`, `sfx` (som em todo movimento) e `animatedSubComponents`.

## 5. Validação e passagem para roteiro falado
1. Rode `python3 tools/validate-story.py work/<slug>/contracts/story.json` até **exit 0**.
2. Transforme os beats aprovados em `contracts/script.json` com `narrationPlan` e `voiceSegments` (1–3 vozes, emoção, entonação, pausas, ênfases, ElevenLabs `eleven_v4`), mantendo máximo de 5 hashtags (1 `#tiktokshopbrasil` + até 4 tags ≥ 50k posts).

## NOVO PADRÃO: histórias SEM humanos atuando (desde 30/12/2026, 14:40 BRT, decisão do Arthur)
- Os vídeos 3D continuam **no Blender** (proibido gerar imagem/vídeo com IA), mas **sem personagens humanos atuando**. Rocketbox (`char_rocketbox_native_v1`, `anim_nla_native_acting_v1`, `anim_rhubarb_viseme_v1`), Snow/Rain (`char_studio_human_v1`) e humanos procedurais (`char_stylized_human_v1/v2`) estão **aposentados** para produções novas; os banimentos antigos continuam. Detalhes: `AGENTS.md` › 2.0.3.
- Escreva a historinha original identificável com **animais estilizados, objetos expressivos, mascotes ou cenas explicativas** (corte transversal, mecanismos, causa e efeito), com narração ou vozes dos personagens e falas do jeito que a galera fala. Em `story.json`, declare `castFormat` (`stylized_animals`, `expressive_objects`, `mascots`, `explainer_3d`, `mixed_nonhuman`) e `subjectKind` em cada personagem.
- Antes de animar, etapa isolada obrigatória de mapa de movimento `contracts/acting-map.json` com `schemaVersion: "2.0"` (`templates/contracts/BRIEF_acting_map.md`): para cada beat e cada sujeito em cena, inclusive quem não fala, planeje papel, emoção, intenção, atenção, ações (técnica, o que se move, tempo, motivo) e retorno ao repouso. Movimento natural, com propósito, sem tremor. Valide com `python3 tools/validate-acting-map.py`.
- Portões: `tools/validate-story.py`, `tools/validate-acting-map.py`, `tools/check-3d-acting-and-grounding.py` (não exige ossos humanos), **prévia curta** em movimento (~5–8 s) antes do render completo e revisão final `/watch`.
- Mantidos: produto só em imagens oficiais originais (nunca modelar o produto), benchmark https://www.instagram.com/reel/DhahZh3h7YT/, zero risada ElevenLabs, `tools/clean-narration-audio.py`, humor TikTok-safe, biblioteca `library/3d/`, economia de tokens.
