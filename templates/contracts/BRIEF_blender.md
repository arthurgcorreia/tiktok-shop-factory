# Brief: cenas 3D no Blender

Leia a seção "O que a retenção mostrou" (o CLI cola abaixo, a partir de `analytics/LEARNINGS.md`). O `s01` é o close do objeto da pessoa, não a peça abstrata do aparelho, e o segundo 2 continua nesse close. O `factory blender` já gerou `timeline.json` (tempos de cada shot, a partir da voz), `overlay.json`, `scene-plan.json` e o esqueleto `blender/<slug>_3d.py` com um `def sNN()` por shot marcado com `TODO_AGENT`.

Para cada shot:
1. Leia `desc`/`kind` no `timeline.json` e o que a voz diz naquele trecho.
2. Modele em massinha fosca com `clay3d` e os helpers do template (`scene`, `camera`, `pop`, `vanish`, `flash`, `glow_disc`, `cutout_plane`, `product_set`). Câmera sempre se movendo.
3. Personagem identificável (`lib/blender/character3d.py`): dor logo depois do gancho, resolvido no fim.
4. Corte transversal para mostrar o mecanismo invisível; momento satisfatório; jeito errado com flash vermelho.
4. Shot do produto: `product_set(ROOT + '/assets/cutout/<arquivo>.png', ...)` — foto REAL recortada.
5. Registre todo movimento/aparição com `EV`/`EVF` (vira efeito sonoro).
6. Teste um frame: `factory render <slug> --test sNN:FRAME` e olhe `qa/test/`. Compare com a referência (`analysis/contact_*.jpg`).
7. Remova todos os `TODO_AGENT` e rode `factory blender <slug>` (valida) e `factory render <slug>`.
Exemplo completo aprovado: `examples/extratora-wap-3d-v1/blender/extratora_3d.py`.
