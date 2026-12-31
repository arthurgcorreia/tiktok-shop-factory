---
name: tiktok-3d-storyteller
description: >-
  Cria historinhas originais identificáveis (contracts/story.json) e roteiros multi-voz para
  vídeos 3D TikTok Shop Brasil. Transforma um produto viral comprovado (>10k curtidas verificadas) em uma
  situação cotidiana universal ("caraca, isso acontece comigo") com personagens com personalidade,
  entrada natural do produto real como solução e easter eggs sutis de meme BR malícia leve e humor sugestivo permitidos dentro do limite TikTok-safe (adultos vestidos, zero nudez ou sexo explícito).
---

# Roteirista de Historinhas 3D Originais (`tiktok-3d-storyteller`)

Use esta skill **sempre antes** de escrever o roteiro falado ou abrir o Blender no fluxo `/3d`.

## 1. Regra central: zero copia e cola
- A referência viral do TikTok (carrinho laranja do TikTok Shop, mais de 10.000 curtidas verificadas e animação 3D ou 2D) serve **apenas** para confirmar demanda do produto e entender a dor do público.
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

## PADRÃO ATUAL: bonequinhos simples de massinha (desde 30/12/2026, 15:21 BRT)
- O Arthur decidiu voltar aos **bonequinhos simples de massinha** (`Usa os bonequinhos mesmo, que fica mais suave`). Isso substitui a regra das 14:40 (`sem humanos atuando`). Ver `AGENTS.md` › 2.0.4.
- Elenco padrão: `char_clay_bonequinho_v1` (`library/3d/characters/clay_bonequinho_v1.py`), com variantes de cabelo, barba, roupa, pele e cores, e movimentos suaves com easing (`anim_bonequinho_motions_v1`).
- `story.json`: `castFormat: "clay_bonequinhos"` (ou `mixed_bonequinhos`) e `subjectKind: "clay_bonequinho"` nos bonequinhos, usando `char_clay_bonequinho_v1`.
- Formato: narração conduzindo, curiosidade/explicação ou situação identificável, planos curtos misturando o bonequinho com closes 3D explicativos, movimento simples, suave e com propósito. Sem exigir lip-sync, mocap ou realismo Pixar.
- Continuam fora: Snow/Rain, Rocketbox, `man-rigged.glb`, `human-muscles-rigged.glb`, Grab3D, humanos de blocos, `character_v2` e os humanos estilizados reprovados do lençol v1.
- Mapa de atuação isolado e leve (`acting-map.json` v2.0), prévia curta antes do render completo e revisão final `/watch` continuam obrigatórios.
