# Catálogo da Biblioteca de Componentes 3D (`library/3d/`)

A fonte única da verdade dos componentes 3D é `library/3d/registry.json`, validada por `python3 tools/validate-3d-library.py` e acessada em Python via `tsf/library3d.py`.

## Como consultar e compor em código

```python
from tsf.library3d import list_components, resolve_params, compose_spec, build_in_blender

# Listar tudo que está pronto em uma categoria
props = list_components(category="props", status="ready")

# Buscar por tags
efeitos = list_components(tags=["efeito", "animado"])

# Resolver parâmetros com variante nomeada + override
params = resolve_params("char_quadruped_dog_v1", variant="caramelo_calor", overrides={"frames": 90})

# Validar e gerar plano completo da cena
plan = compose_spec([
    {"id": "set_living_room_diorama_v1", "variant": "sala_calor"},
    {"id": "char_quadruped_dog_v1", "variant": "caramelo_calor"},
    {"id": "prop_sparkles_v1", "variant": "dourado_aura"},
])

# Dentro do Blender (bpy): instanciar diretamente
dog = build_in_blender("char_quadruped_dog_v1", variant="caramelo_aliviado", frames=60)
```

## Categorias oficiais (`library/3d/`)
- `characters`: personagens base estilizados (semeado: `char_quadruped_dog_v1` de `lib/blender/clay_actor3d.py`; próximo passo: `char_human_base_v1` conforme plano em `library/3d/README.md`).
- `hair`, `beards`, `eyebrows`, `clothes`, `accessories`: módulos combináveis para dar identidade única a cada personagem (roupas com suporte a estampas sutis de meme como `67` e `farmando aura`).
- `sets`: ambientes reutilizáveis (`set_living_room_diorama_v1`, `set_bathroom_v1`, `set_cafe_date_v1`).
- `props`: móveis, objetos cotidianos e efeitos animados (`prop_armchair_v1`, `prop_standing_fan_v1`, `prop_thermometer_v1`, `prop_mug_v1`, `prop_mirror_v1`, `prop_plant_v1`, `prop_stink_waves_v1`, `prop_sparkles_v1`).
- `materials`: shaders PBR texturizados (`mat_pbr_textured_v1`, `mat_tile_floor_v1`, `mat_knit_fabric_v1`, `mat_real_product_card_v1`).
- `expressions`: olhos catchlight, pálpebras e visemas (`expr_catchlight_eyes_v1`).
- `animations`: loops de respiração, cabeça viva e câmera (`anim_breathe_v1`, `anim_idle_head_v1`, `anim_camera_orbit_v1`).

## Itens permanentemente banidos (AGENTS.md › 2.2)
Nunca usar nem registrar:
- `lib/blender/character3d.py` (`person`, `character_v2`)
- `man-rigged.glb`, `human-muscles-rigged.glb`, qualquer modelo stock/rigado Grab3D
- `add_stylized_diorama_human` / `DioramaHuman`
- Qualquer modelo 3D do produto anunciado (o produto só entra como foto/vídeo real via `mat_real_product_card_v1`).
