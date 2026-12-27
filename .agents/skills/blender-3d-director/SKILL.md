---
name: blender-3d-director
description: >-
  Use this skill whenever designing, writing, reviewing, or upgrading Blender 3D explainer
  scenes (tiktok-shop-factory, FORMATO_3D_PADRAO, scenes_template.py, blender/*_3d.py).
  Enforces the 3D v3 diorama clay standard: AgX lighting, furnished sets, living clay
  actors, real product photos, and mandatory pre-render frame audits.
---

> **Desde 25/12/2026:** o foco padrão atual de produção é o **2D HyperFrames** (`AGENTS.md` › 2.0); use esta skill 3D só quando o Arthur pedir 3D. **Desde 27/12/2026:** vídeos 3D seguem o padrão 3D v3 (diorama clay) tirado de `tapete-gelado-cachorro-3d-v1`, sem copiar o cachorro, a sala ou o produto. **Banimento permanente:** nada de bonecos 3D prontos/stock rigados (Grab3D `man-rigged.glb`, `human-muscles-rigged.glb`), nada do boneco procedural Python antigo (`lib/blender/character3d.py`) e nada de humano de blocos (`AGENTS.md` › 2.2). Referências: garimpo `python3 scripts/garimpo_videos_ia.py --out-dir /workspace/garimpo-ia --max-videos 20` (`AGENTS.md` › 2.3).

# Diretor de Cenas 3D v3 (diorama clay)

Esta skill garante qualidade técnica de estúdio em todo vídeo 3D: diorama habitado, personagem clay com vida, foto original do produto, câmera viva e capa dedicada.

Leia os detalhes sob demanda:
- Catálogo: [component_catalog.md](./references/component_catalog.md)
- Rubrica: [shot_craft_rubric.md](./references/shot_craft_rubric.md)

## Regra das 3 Camadas (obrigatória em TODO shot `def sNN()`)

1. **Camada 1 — Herói / Ação:** personagem clay (`clay_actor3d`) atuando, corte da anatomia/efeito/fenômeno, ou foto original real do produto.
2. **Camada 2 — Diorama em profundidade:** `diorama3d` ou ambiente rico com ≥ 4–6 elementos. Paleta e props variam por vídeo.
3. **Camada 3 — Efeito vivo:** ondas, brilhos, setas, ventilador, termômetro ou infográfico `scene_kit3d`.

## Produto real: PROIBIDO recriar ou modelar o produto em código (desde 24/12/2026, 08:42 BRT)
- Nunca modele o produto no Blender e nunca mostre peças internas inexistentes.
- Sempre que o produto aparecer (vídeo, cena 3D ou `s_cover`), use só a foto original real.
- Ver `AGENTS.md` › 2.1.

## Ofício técnico
- `studio_shot` / `clay_studio3d`: AgX Punchy, PBR com subsurface, câmera TRACK_TO, luz de 3 pontos.
- Personagem aterrado em z=0, olhos com catchlight, respiração e idle. Sem humano de blocos.
- Câmera sempre em movimento a 30 fps. Todo evento com `EV`/`EVF`.
- Reveal: `hero_photo` / `real_product` + diorama preenchido, sem céu morto.
- Capa: `s_cover()` própria, título fora do rosto.
