# Modelo: explicador 3D "como funciona" (FORMATO_3D_PADRAO)

Você não copia nada à mão: `factory blender <slug>` gera `work/<slug>/blender/<slug>_3d.py` a partir de `scenes_template.py`,
com um `def sNN()` por shot do `timeline.json` (marcados com `TODO_AGENT`). O agente modela cada cena e remove os marcadores.

- Harness (topo e rodapé): argumentos, eventos SFX v3 (`EV`/`EVF`), Cycles + OIDN, GPU opcional, caminhos relativos a `ROOT`. **Não mude a interface.**
- Qualidade técnica de `tapete-gelado-cachorro-3d-v1`, sem copiar o vídeo. Visual segue `contracts/reference-blueprint.json`. Helpers: `studio_shot`, `diorama`, `actor`, `real_product`, `hero_photo`, `cam_look`.
- Bibliotecas: `lib/blender/clay_studio3d.py`, `diorama3d.py`, `clay_actor3d.py`, `clay3d.py`, `scene_kit3d.py`. Overlay: `overlay_lib.py` via `lib/compose/compose.py` (karaoke + capa `s_cover`).
- Helpers legado ainda disponíveis: `pop`, `vanish`, `flash`, `cutout_plane`, `scene`, `camera`, `product_set`.
- Exemplos históricos: `examples/extratora-wap-3d-v1/` e `examples/papa-bolinhas-3d-v2/`. Referência de qualidade atual: `deliveries/tapete-gelado-cachorro-3d-v1/`.
- Teste de um frame: `factory render <slug> --test s05:40` (sai em `work/<slug>/qa/test/`).
