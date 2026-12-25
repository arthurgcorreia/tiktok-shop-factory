---
name: blender-3d-director
description: >-
  Use this skill whenever designing, writing, reviewing, or upgrading Blender 3D explainer
  scenes (tiktok-shop-factory, FORMATO_3D_PADRAO, scenes_template.py, blender/*_3d.py).
  Enforces the 3D v2 "Cena Rica" visual standard with 3-layer composition, articulated
  character_v2 rigs, procedural environments from scene_kit3d, 3D infographics, and
  mandatory pre-render frame audits.
---

> **Desde 25/12/2026:** o foco padrão atual de produção é o **2D HyperFrames** (`AGENTS.md` › 2.0); use esta skill 3D só quando o Arthur pedir 3D. **Banimento permanente:** nada de bonecos 3D prontos/stock rigados (Grab3D `man-rigged.glb`, `human-muscles-rigged.glb`) nem do boneco procedural Python antigo (`lib/blender/character3d.py`) (`AGENTS.md` › 2.2). Referências: garimpo `python3 scripts/garimpo_videos_ia.py --out-dir /workspace/garimpo-ia --max-videos 20` (`AGENTS.md` › 2.3).

# Diretor de Cenas 3D v2 ("Cena Rica")

Esta skill garante que todo vídeo 3D do **Faro de Produtos** tenha densidade visual de estúdio — **nunca** "dois bonecos parados num fundo vazio", **nunca** plástico liso sem textura e **nunca** céu morto acima do produto.

Leia os detalhes sob demanda:
- Catálogo completo de componentes: [component_catalog.md](./references/component_catalog.md)
- Rubrica de qualidade quadro a quadro: [shot_craft_rubric.md](./references/shot_craft_rubric.md)

## Regra das 3 Camadas (obrigatória em TODO shot `def sNN()`)

Cada shot precisa ter simultaneamente:
1. **Camada 1 — Herói / Ação principal:** personagem `character_v2` atuando, corte transversal multi-peça da anatomia/efeito/fenômeno, mecanismo animado (que não seja o produto) ou recorte fotográfico real do produto.
2. **Camada 2 — Cenário 3D completo em profundidade:** ambiente real de `scene_kit3d` (`env_bathroom`, `env_cafe_date`, `env_living_room`, `env_bedroom`, `env_studio_stage`) ou bloco anatômico/mecânico rico com **≥ 4–6 elementos 3D** em primeiro, médio e fundo planos.
3. **Camada 3 — Elemento dinâmico / infográfico 3D:** pelo menos 1 componente vivo contando a história visual (`gauge_3d`, `timer_3d`, `progress_bar_3d`, `badge_check_3d`, `badge_x_3d`, `magnifier_ring_3d`, `split_divider_3d`, `water_jet_3d`, `particle_burst_3d`, `prop_sparkles`, `prop_stink_waves`, `prop_heart_3d`).

## Produto real: PROIBIDO recriar ou modelar o produto em código (desde 24/12/2026, 08:42 BRT)
- Nunca modele o produto no Blender (malhas procedurais/props) e nunca mostre peças internas que não existem no produto original (restrição no TikTok por um irrigador bucal recriado em 3D).
- Sempre que o produto aparecer (vídeo, cena 3D ou `s_cover`), use só o recorte da foto original real (`assets/cutout/`), com cenário/pedestal/props ao redor.
- Corte transversal e "mecanismo interno" valem para anatomia, efeito ou fenômeno, nunca para o produto. Ver `AGENTS.md` › 2.1.

## Regras Anti-Vazio e de Acabamento

- **Proibido "2 bonecos num fundo vazio":** personagens sempre atuam dentro de um ambiente `env_*` coerente com a cena.
- **Proibido > 35% de céu/fundo morto no reveal do produto:** use `hero_product_stage(...)` (arco luminoso + pedestal chanfrado duplo + partículas + props 3D do produto orbitando).
- **Personagem `character_v2` obrigatório:** pernas completas, tênis com sola branca, juntas contínuas em ombros/cotovelos/punhos, mãos com polegar e dedos, pálpebras piscando (`animate_blink`), respiração (`animate_breathe`) e expressões (`set_expression`).
- **Cortes transversais multi-peça:** mínimo de 4 subcomponentes + 1 infográfico 3D (`gauge_3d`, `progress_bar_3d` ou `magnifier_ring_3d`) + ação contínua (fluxo, pistão, partículas) — da anatomia, do efeito ou do fenômeno, nunca do produto nem de peças internas inventadas dele.
- **Materiais procedurais táteis (`clay3d` v2):** use `clay_textured`, `tile_mat`, `wood_mat`, `metal_mat`, `glass_mat` e `emissive_mat`. Combine com `lighting_preset(...)` adequado ao clima (`bathroom_clean`, `cozy_indoor`, `dramatic_macro`, `hero_product`, `studio_bright`).
- **Ritmo e câmera:** movimento real a 30 fps (`camera`, `cam_dolly_arc`, `cam_micro_shake`, `float_bob`, `bounce_in`). Zero shot parado! Registre todo movimento/aparição com `EV`/`EVF`.
- **Capa dedicada 3D (`def s_cover()`):** composição própria fora do vídeo, alto contraste, produto real grande + elemento de ação 3D + personagem com rosto 100% livre na área segura.

## Validação obrigatória ANTES do render completo

1. Valide o contrato:
   `python factory.py blender <slug>`
2. Rode o auditor estático de densidade 3D v2:
   `python tools/audit-3d-scene.py work/<slug>/blender/<slug_underscore>_3d.py`
3. Renderize frames de teste (`720x1280`, 6 amostras, OIDN) nos shots-chave e na capa:
   `python factory.py render <slug> --test s01:15` (repita para ambiente, corte, mito, jeito errado, reveal do produto, CTA e `s_cover:1`).
4. **Abra CADA PNG em `qa/test/`** e confira com a [rubrica](./references/shot_craft_rubric.md): sem vazio, sem braço solto, sem sombra dura estranha, texto/produto enquadrados. Só então dispare o render completo (`720x1280`, 6 amostras, OIDN, `--existing skip`).
