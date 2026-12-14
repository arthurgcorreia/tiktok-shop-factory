# Modelo: explicador 3D "como funciona" (FORMATO_3D_PADRAO)

Você não copia nada à mão: `factory blender <slug>` gera `work/<slug>/blender/<slug>_3d.py` a partir de `scenes_template.py`,
com um `def sNN()` por shot do `timeline.json` (marcados com `TODO_AGENT`). O agente modela cada cena e remove os marcadores.

- Harness (topo e rodapé): argumentos, eventos SFX v3 (`EV`/`EVF`), Cycles + OIDN, GPU opcional, caminhos relativos a `ROOT`. **Não mude a interface.**
- Helpers genéricos (do vídeo aprovado extratora-wap-3d-v1): `pop`, `vanish`, `flash`, `glow_disc`, `cutout_plane`, `soft_shadow`, `scene`, `camera`, `product_set` (foto real recortada flutuando).
- Geometria: `lib/blender/clay3d.py`. Overlay 2D (legendas, pílulas, seta): `lib/blender/overlay_lib.py` via `lib/compose/compose.py`.
- Exemplos completos: `examples/extratora-wap-3d-v1/blender/extratora_3d.py` e `examples/papa-bolinhas-3d-v2/blender/papa_bolinhas_3d.py`.
- Teste de um frame: `factory render <slug> --test s05:40` (sai em `work/<slug>/qa/test/`).
