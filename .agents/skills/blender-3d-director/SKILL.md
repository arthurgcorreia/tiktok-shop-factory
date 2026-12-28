---
name: blender-3d-director
description: >-
  Use this skill whenever designing, writing, reviewing, or upgrading Blender 3D explainer
  scenes (tiktok-shop-factory, FORMATO_3D_PADRAO, scenes_template.py, blender/*_3d.py).
  Enforces technical 3D quality and replication of the viral reference: lighting, depth,
  living characters matching the reference, real product photos, and pre-render audits.
---

> **Desde 28/12/2026:** o padrão de produção é o **3D**, replicando a referência (`AGENTS.md` › 2.0). `tapete-gelado-cachorro-3d-v1` é qualidade técnica, não molde visual. **Banimento permanente:** nada de bonecos 3D prontos/stock rigados (Grab3D `man-rigged.glb`, `human-muscles-rigged.glb`), nada do boneco procedural Python antigo (`lib/blender/character3d.py`) e nada de humano de blocos (`AGENTS.md` › 2.2). Referências: garimpo `python3 scripts/garimpo_videos_ia.py --out-dir /workspace/garimpo-ia --max-videos 20 --prefer-format 3d`.

# Diretor de Cenas 3D

Esta skill garante qualidade técnica de estúdio e fidelidade à referência: leia `contracts/reference-blueprint.json` antes de modelar. Personagem, cenário, paleta e câmera seguem o original. Foto original do produto, câmera viva e capa dedicada.

Leia os detalhes sob demanda:
- Catálogo: [component_catalog.md](./references/component_catalog.md)
- Rubrica: [shot_craft_rubric.md](./references/shot_craft_rubric.md)

## Regra das 3 Camadas (quando a referência pedir profundidade / diorama)

1. **Camada 1 — Herói / Ação:** personagem clay (`clay_actor3d`) atuando, corte da anatomia/efeito/fenômeno, ou foto original real do produto.
2. **Camada 2 — Diorama em profundidade:** `diorama3d` ou ambiente rico com ≥ 4–6 elementos. Paleta e props variam por vídeo.
3. **Camada 3 — Efeito vivo:** ondas, brilhos, setas, ventilador, termômetro ou infográfico `scene_kit3d`.

## Produto real: PROIBIDO recriar ou modelar o produto em código (desde 24/12/2026, 08:42 BRT)
- Nunca modele o produto no Blender e nunca mostre peças internas inexistentes.
- Sempre que o produto aparecer (vídeo, cena 3D ou `s_cover`), use só a foto ou o vídeo original real.
- Edição de alto nível (`AGENTS.md` › 2.4): tipografia cinética, grade CC, float, speed ramp, flash e tremor no ritmo da música, adaptados a cada vídeo. Nunca crave clipe ou template fixo.
- Ver `AGENTS.md` › 2.1.

## Ofício técnico
- `studio_shot` / `clay_studio3d`: AgX Punchy, PBR com subsurface, câmera TRACK_TO, luz de 3 pontos.
- Personagem aterrado em z=0, olhos com catchlight, respiração e idle. Sem humano de blocos.
- Câmera sempre em movimento a 30 fps. Todo evento com `EV`/`EVF`.
- Reveal: `hero_photo` / `real_product` + diorama preenchido, sem céu morto.
- Capa: `s_cover()` própria, título fora do rosto.
