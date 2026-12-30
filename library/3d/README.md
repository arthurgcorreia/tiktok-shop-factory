# Biblioteca de Componentes 3D (`library/3d/`)

Padrão adotado em **29/12/2026** (decisão do Arthur): toda produção padrão é **100% 3D no Blender** (5 vídeos/dia), contando **historinhas originais** com personagens expressivos e reaproveitando uma **biblioteca viva de componentes 3D definidos em código Python paramétrico**.

O objetivo é ficar **mais rápido, mais consistente e mais barato em tokens/tempo** a cada vídeo: em vez de reescrever tudo do zero, cada produção mapeia os componentes necessários em `contracts/story.json`, reutiliza o que já existe em `library/3d/registry.json` com novas combinações/variantes e cria apenas as peças novas — já parametrizadas e com múltiplas variantes — para os vídeos seguintes.

## Estrutura de pastas

- `characters/` — corpos e cabeças base estilizados (nunca os bonecos banidos).
- `hair/` — cortes e penteados paramétricos (curto, cacheado, coque, franja, raspado, etc.).
- `beards/` — estilos de barba/bigode (cerrada, cavanhaque, bigode, falhada, lisa).
- `eyebrows/` — sobrancelhas expressivas animáveis (arqueada, franzida, surpresa, grossa/fina).
- `clothes/` — camisetas, moletons, calças, shorts, tênis (com suporte a estampas de easter egg sutis, ex.: `67`, `farmando aura`).
- `accessories/` — óculos, bonés, relógios, fones, mochilas, correntes.
- `props/` — objetos de cena e efeitos visuais (caneca, espelho, ventilador, planta, ondas de odor/calor, brilhos).
- `sets/` — ambientes reutilizáveis (sala de estar, banheiro, cafeteria, quarto, escritório, academia).
- `materials/` — materiais PBR texturizados (pele com subsurface, tecido/malha, madeira, azulejo, metal, vidro, cartão de foto real do produto). Para os bonequinhos e seus cenários, preserve a massinha original limpa, colorida e macia (`clay3d.clay`); não aplique texturas realistas neles.
- `expressions/` — olhos com catchlight, pálpebras, bocas/visemas e presets de expressão facial.
- `animations/` — loops e clipes reutilizáveis (respiração, piscada, fala/lip-sync, idle de cabeça, gestos de mão, movimentos de câmera).
- `previews/` — miniaturas (`<id>.png`) renderizadas de cada componente.
- `registry.json` — manifesto único com todos os componentes registrados.
- `registry.schema.json` — contrato JSON Schema do manifesto.
- `api.py` — API Python para listar, buscar, resolver variantes, compor planos e instanciar no Blender.

## Banimentos permanentes (AGENTS.md › 2.2)

Nunca registre nem importe na biblioteca:
- O boneco procedural Python antigo (`AGENTS.md` › 2.2), rejeitado como feio e artificial.
- Bonecos stock/prontos rigados de bancos externos (`AGENTS.md` › 2.2).
- Humanos de blocos (`AGENTS.md` › 2.2).
- Modelos 3D do **produto anunciado** — o produto aparece **apenas** via fotos/vídeos reais (`mat_real_product_card_v1`).

A validação automática de banimentos roda em `tools/validate-3d-library.py` e `tools/check-instruction-parity.py`.

## Uso rápido da API

```python
from tsf.library3d import list_components, resolve_params, compose_spec

# Listar cenários prontos
sets = list_components(category="sets", status="ready")

# Resolver parâmetros de uma variante
dog_params = resolve_params("char_quadruped_dog_v1", variant="caramelo_calor")

# Montar plano validado de composição a partir de contracts/story.json
plan = compose_spec([
    {"id": "set_living_room_diorama_v1", "variant": "sala_calor"},
    {"id": "char_quadruped_dog_v1", "variant": "caramelo_calor"},
])
```

Validação obrigatória (também roda em `scripts/run-guards.py`):

```bash
python3 tools/validate-3d-library.py
```

## Plano para os primeiros personagens humanos originais (próxima etapa)

O padrão de referência de acabamento e carisma é o cachorro de `tapete-gelado-cachorro-3d-v1` (`char_quadruped_dog_v1`). Ao construir os primeiros personagens humanos na primeira produção de historinha, siga esta arquitetura modular:

1. **`char_human_base_v1` (`library/3d/characters/human_base_v1.py`):**
   - Proporção estilizada carismática (cabeça ~1:4.5 da altura total, silhueta limpa em Subsurf nível 2, pés aterrados em `z=0`).
   - Parâmetros obrigatórios: `body_type` (`slim` | `average` | `athletic` | `stocky`), `skin_tone`, `height_scale`, `head_shape` (`round` | `oval` | `square`).
   - **Sub-componentes obrigatoriamente separados e animáveis:** `head_pivot`, `eye_l`, `eye_r`, `eyelid_l`, `eyelid_r`, `brow_l`, `brow_r`, `mouth_rig` (visemas `rest/A/E/I/O/U/smile/frown/shock`), `torso_breathe`, `arm_l`, `arm_r`, `hand_l`, `hand_r`, `leg_l`, `leg_r`.
   - Bonequinhos: use `char_clay_bonequinho_v1` e preserve sua massinha original, limpa e macia, com pele em `subsurface`; sem micro-textura realista.
2. **Pacote inicial de variações combináveis (criar 2–3 variantes por categoria conforme a primeira história pedir):**
   - `hair/`: `hair_short_textured_v1`, `hair_curly_volume_v1`, `hair_ponytail_v1`.
   - `beards/`: `beard_stubble_v1`, `beard_mustache_v1`, `beard_full_short_v1`.
   - `eyebrows/`: `eyebrows_expressive_v1` (espessura, arco e animação por keyframe).
   - `clothes/`: `clothes_tshirt_v1` (aceita `print_text` / textura de estampa para easter eggs sutis como `"67"` ou `"FARMANDO AURA"`), `clothes_hoodie_v1`, `clothes_pants_v1`, `clothes_sneakers_v1`.
   - `expressions/`: `expr_human_visemes_v1` (sincronização labial por `voice.json` + piscada automática a cada 2,5–4 s).
3. **Regra de ouro ao criar qualquer componente novo:**
   - Nunca crie uma peça "só para este vídeo". Crie com parâmetros e pelo menos **2 variantes nomeadas** em `registry.json`.
   - Renderize uma miniatura limpa em `library/3d/previews/<id>.png` e registre o slug do vídeo em `usedInVideos`.
