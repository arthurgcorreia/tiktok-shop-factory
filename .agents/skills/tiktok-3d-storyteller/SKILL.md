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

## Seleção obrigatória de estilo 3D (Regra 2.0.9)
- Antes de `story.json` e `acting-map.json`, avalie ≥ 3 estilos de `library/styles/index.json` com a rubrica fixa, salve `contracts/style-choice.json` e valide com `python3 tools/validate-style-choice.py`.
- Ritmo alvo: planos de 1,2–2,8 s (máx. 3,0 s), troca de cenário/enquadramento antes de 15 s e iluminação de 3 pontos (Key + Fill + Rim).
