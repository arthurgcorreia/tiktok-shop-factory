---
name: blender-component-library
description: >-
  Gerencia, reutiliza e expande a biblioteca paramétrica de componentes 3D (library/3d/) do
  tiktok-shop-factory. Garante mapeamento completo antes da modelagem, reuso inteligente com
  variações, criação de peças novas parametrizadas com múltiplas variantes, registro em
  library/3d/registry.json, miniaturas em library/3d/previews/ e bloqueio de assets banidos.
---

# Curador da Biblioteca de Componentes 3D (`blender-component-library`)

Use esta skill em **todo vídeo 3D** logo após aprovar `contracts/story.json`, para que nossa produção fique cada vez mais rápida, barata e consistente sem nunca repetir a mesma cara de vídeo.

## 1. Sempre consultar antes de modelar
Use a API `tsf/library3d.py`:
```python
from tsf.library3d import list_components, resolve_params, compose_spec
```
- Verifique o que já existe em `library/3d/registry.json` nas 11 categorias: `characters`, `hair`, `beards`, `eyebrows`, `clothes`, `accessories`, `props`, `sets`, `materials`, `expressions`, `animations`.
- Reutilize componentes existentes trocando `variant` e `params` (cores, proporções, roupa, cabelo, barba, iluminação) para compor personagens e ambientes únicos.

## 2. Como criar um componente novo (quando faltar na biblioteca)
Quando `story.json > componentMap.created` pedir uma peça nova:
1. Crie um arquivo Python limpo e autossuficiente em `library/3d/<categoria>/<nome_v1>.py`.
2. Exponha uma função entrypoint clara com **parâmetros editáveis** (cor, escala, estilo, frames, mood, texto de estampa quando aplicável).
3. Separe **sub-componentes animáveis** com pivots próprios (ex.: olhos, pálpebras, sobrancelhas, boca/visemas, mãos, peças móveis de props) e aterre personagens em `z=0`.
4. **Visual dos bonequinhos (prioridade):** Massinha original, limpa, colorida, fosca e macia (`clay3d.clay`), como em `corda-pular-3d-v1` e no Kokeshi. Preserve os materiais do componente: não aplique texturas realistas, micro-relevo ou `cinematic_craft_v1` nos bonequinhos. Use `setup_bonequinho_scene()` de `clay_bonequinho_v1` (Cycles, cor `Standard`, luz de estúdio macia original e cenário colorido), variando as cores e os objetos do cenário. Outros cenários e objetos podem ter texturas discretas, sem mudar esse visual.
5. Registre o componente em `library/3d/registry.json` com:
   - `id` único (`<cat>_<nome>_v1`), `category`, `module`, `entrypoint`, `tags`
   - `params` com tipos, defaults e enums/limites
   - **mínimo 2 `variants` nomeadas** para reuso imediato em vídeos futuros
   - `subComponents` listando cada parte animável
   - `previewThumbnail`: renderize um frame quadrado/limpo em `library/3d/previews/<id>.png`
   - `usedInVideos`: adicione o slug do vídeo atual (ou use `register_usage(id, slug, save=True)`).

## 3. Regras invioláveis
- **Banimentos permanentes (`AGENTS.md` › 2.2):** nunca importe nem registre `character3d.py`, `character_v2`, `man-rigged.glb`, `human-muscles-rigged.glb`, Grab3D ou humano de blocos.
  - **Atualização 30/12/2026 15:21 BRT:** o estilo simples de massinha está liberado somente pelo componente `char_clay_bonequinho_v1`; `character_v2` continua proibido.
- **Produto real (`AGENTS.md` › 2.1):** nunca crie um componente 3D que modele o produto anunciado. O produto entra só por foto/vídeo real (`mat_real_product_card_v1`).
- **Validação obrigatória:** rode `python3 tools/validate-3d-library.py` antes de commitar qualquer mudança na biblioteca.

## Humanos de estúdio (`char_studio_human_v1`)
 _(Superado em 30/12/2026 15:21 BRT: o padrão são os bonequinhos simples de massinha, `char_clay_bonequinho_v1`; Snow/Rain, Rocketbox e `character_v2` continuam fora. Ver `AGENTS.md` › 2.0.4.)_
- Para personagens humanos, prefira rigs profissionais de estúdio com controles faciais (Blender Studio Snow v4 e Rain v3, CC-BY 4.0 via `library/3d/characters/fetch_studio_rigs.py`), customizando cores/roupas/cabelo por código. Mantenha banidos apenas `character3d.py`, `character_v2.py`, `man-rigged.glb`, `human-muscles-rigged.glb` e Grab3D.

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
