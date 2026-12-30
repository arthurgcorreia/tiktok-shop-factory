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
4. Aplique **materiais PBR texturizados** (`library/3d/materials/`) — proibido plástico liso.
5. Registre o componente em `library/3d/registry.json` com:
   - `id` único (`<cat>_<nome>_v1`), `category`, `module`, `entrypoint`, `tags`
   - `params` com tipos, defaults e enums/limites
   - **mínimo 2 `variants` nomeadas** para reuso imediato em vídeos futuros
   - `subComponents` listando cada parte animável
   - `previewThumbnail`: renderize um frame quadrado/limpo em `library/3d/previews/<id>.png`
   - `usedInVideos`: adicione o slug do vídeo atual (ou use `register_usage(id, slug, save=True)`).

## 3. Regras invioláveis
- **Banimentos permanentes (`AGENTS.md` › 2.2):** nunca importe nem registre `character3d.py`, `character_v2`, `man-rigged.glb`, `human-muscles-rigged.glb`, Grab3D ou humano de blocos.
- **Produto real (`AGENTS.md` › 2.1):** nunca crie um componente 3D que modele o produto anunciado. O produto entra só por foto/vídeo real (`mat_real_product_card_v1`).
- **Validação obrigatória:** rode `python3 tools/validate-3d-library.py` antes de commitar qualquer mudança na biblioteca.

## Humanos de estúdio (`char_studio_human_v1`)
- Para personagens humanos, prefira rigs profissionais de estúdio com controles faciais (Blender Studio Snow v4 e Rain v3, CC-BY 4.0 via `library/3d/characters/fetch_studio_rigs.py`), customizando cores/roupas/cabelo por código. Mantenha banidos apenas `character3d.py`, `character_v2.py`, `man-rigged.glb`, `human-muscles-rigged.glb` e Grab3D.

## NOVO PADRÃO: histórias SEM humanos atuando (desde 30/12/2026, 14:40 BRT, decisão do Arthur)
- Os vídeos 3D continuam **no Blender** (proibido gerar imagem/vídeo com IA), mas **sem personagens humanos atuando**. Rocketbox (`char_rocketbox_native_v1`, `anim_nla_native_acting_v1`, `anim_rhubarb_viseme_v1`), Snow/Rain (`char_studio_human_v1`) e humanos procedurais (`char_stylized_human_v1/v2`) estão **aposentados** para produções novas; os banimentos antigos continuam. Detalhes: `AGENTS.md` › 2.0.3.
- Priorize e crie componentes não humanos: animais estilizados (ex.: `char_quadruped_dog_v1`), mascotes, objetos expressivos com olhos/expressão simples, elementos explicativos (cortes, mecanismos, setas 3D) e animações de câmera, física, squash/stretch e transformação, sempre com ≥ 2 variantes. Não use componentes humanos aposentados em produções novas.
- Antes de animar, etapa isolada obrigatória de mapa de movimento `contracts/acting-map.json` com `schemaVersion: "2.0"` (`templates/contracts/BRIEF_acting_map.md`): para cada beat e cada sujeito em cena, inclusive quem não fala, planeje papel, emoção, intenção, atenção, ações (técnica, o que se move, tempo, motivo) e retorno ao repouso. Movimento natural, com propósito, sem tremor. Valide com `python3 tools/validate-acting-map.py`.
- Portões: `tools/validate-story.py`, `tools/validate-acting-map.py`, `tools/check-3d-acting-and-grounding.py` (não exige ossos humanos), **prévia curta** em movimento (~5–8 s) antes do render completo e revisão final `/watch`.
- Mantidos: produto só em imagens oficiais originais (nunca modelar o produto), benchmark https://www.instagram.com/reel/DhahZh3h7YT/, zero risada ElevenLabs, `tools/clean-narration-audio.py`, humor TikTok-safe, biblioteca `library/3d/`, economia de tokens.
