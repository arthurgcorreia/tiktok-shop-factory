# Brief: cenas 3D no Blender (padrão 3D v2 — Cena Rica)

Leia a seção "O que a retenção mostrou" (o CLI cola abaixo, a partir de `analytics/LEARNINGS.md`) e siga a skill `.agents/skills/blender-3d-director/SKILL.md`. O `s01` é o close do objeto da pessoa, não a peça abstrata do aparelho, e o segundo 2 continua nesse close. O `factory blender` já gerou `timeline.json`, `overlay.json`, `scene-plan.json` e o esqueleto `blender/<slug>_3d.py` com um `def sNN()` por shot marcado com `TODO_AGENT`.

**Produto real (desde 24/12/2026, 08:42 BRT):** PROIBIDO recriar ou modelar o produto em código (Blender) e PROIBIDO inventar/mostrar peças internas que não existem no produto original. Sempre que o produto aparecer, inclusive em `s_cover()`, use só o recorte da foto original real (`assets/cutout/`). Ver `AGENTS.md` › 2.1.

## Regra das 3 Camadas em TODO shot
1. **Herói / Ação:** `P3.character_v2(...)` atuando (nunca peão sem pernas!), corte transversal multi-peça da anatomia/efeito/fenômeno, mecanismo animado (que não seja o produto) ou recorte fotográfico real do produto.
2. **Cenário 3D completo em profundidade:** `SK.env_bathroom`, `SK.env_cafe_date`, `SK.env_living_room`, `SK.env_bedroom`, `SK.env_studio_stage` ou bloco anatômico/mecânico rico com **≥ 4–6 elementos 3D**. **Proibido** dois bonecos soltos no fundo vazio.
3. **Elemento dinâmico / infográfico 3D:** `SK.gauge_3d`, `SK.timer_3d`, `SK.progress_bar_3d`, `SK.badge_check_3d`, `SK.badge_x_3d`, `SK.magnifier_ring_3d`, `SK.split_divider_3d`, `SK.water_jet_3d`, `SK.particle_burst_3d`, `SK.prop_sparkles`, `SK.prop_stink_waves` ou `SK.prop_heart_3d`.

## Checklist prático por shot
1. Leia `desc`/`kind` no `timeline.json` e o que a voz diz naquele trecho.
2. Use materiais táteis de `clay3d` v2 (`clay_textured`, `tile_mat`, `wood_mat`, `metal_mat`, `glass_mat`, `emissive_mat`) e `C.lighting_preset(...)` adequado.
3. Câmera sempre se movendo a 30 fps (`camera`, `C.cam_dolly_arc`, `C.cam_micro_shake`). Registre todo movimento/aparição com `EV`/`EVF` (vira SFX v3).
4. Personagem identificável (`P3.character_v2`): juntas contínuas, mãos com dedos, pálpebras piscando (`P3.animate_blink`), respiração (`P3.animate_breathe`), expressões (`P3.set_expression`) e poses (`P3.set_pose`).
5. Corte transversal multi-peça (≥ 4 subcomponentes + 1 infográfico 3D) da anatomia, do efeito ou do fenômeno — **nunca** do produto; momento satisfatório com partículas/brilho; jeito errado com flash vermelho e `SK.badge_x_3d`.
6. Shot do produto real (~75%): `hero_product_stage(ROOT + '/assets/cutout/<arquivo>.png', ...)` — arco luminoso + pedestal chanfrado duplo + props 3D temáticos orbitando (zero metade superior vazia!).
7. Defina `def s_cover():` com composição própria para a capa dedicada (`docs/CAPA_PADRAO.md`).
8. Remova todos os `TODO_AGENT`, valide com `factory blender <slug>` e rode `python tools/audit-3d-scene.py work/<slug>/blender/<slug_underscore>_3d.py`.
9. Renderize frames de teste (`factory render <slug> --test sNN:FRAME` e `--test s_cover:1`), abra os PNGs em `qa/test/` e corrija qualquer vazio/enquadramento antes do render completo (`720x1280`, `6` amostras, `OIDN`, `--existing skip`).
