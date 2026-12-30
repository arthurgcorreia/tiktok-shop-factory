# Brief: cenas 3D no Blender (padrão 3D v3 — diorama clay)

Leia a seção "O que a retenção mostrou" (o CLI cola abaixo, a partir de `analytics/LEARNINGS.md`) e siga a skill `.agents/skills/blender-3d-director/SKILL.md`. Qualidade técnica de referência: `deliveries/tapete-gelado-cachorro-3d-v1`. Não copie o personagem, a sala nem o produto desse vídeo. O `factory blender` já gerou `timeline.json`, `overlay.json`, `scene-plan.json` e o esqueleto `blender/<slug>_3d.py` com um `def sNN()` por shot marcado com `TODO_AGENT`.

**Produto real (desde 24/12/2026, 08:42 BRT):** PROIBIDO recriar ou modelar o produto em código (Blender) e PROIBIDO inventar/mostrar peças internas que não existem no produto original. Sempre que o produto aparecer, inclusive em `s_cover()`, use só a foto original real (`assets/cutout/` ou recorte equivalente). Ver `AGENTS.md` › 2.1.

**Personagens:** padrão = bonequinhos simples de massinha (`char_clay_bonequinho_v1`, desde 30/12/2026 15:21 BRT). Proibidos: `character_v2`, Snow/Rain, Rocketbox, modelos stock/rigados e humano de blocos (`AGENTS.md` › 2.0.4).

## Regra das 3 Camadas em TODO shot
1. **Herói / Ação:** personagem clay com vida (`actor` / `clay_actor3d.build_quadruped` ou acting próprio no mesmo ofício), corte da anatomia/efeito/fenômeno, ou foto original real do produto.
2. **Diorama 3D completo em profundidade:** `diorama()` / `DR.build_furnished_diorama` ou ambiente rico com **≥ 4–6 elementos 3D**. **Proibido** fundo vazio.
3. **Elemento dinâmico / infográfico 3D:** `CS.add_heat_waves`, `CS.add_sparkles`, `CS.add_thermal_arrow`, ventilador, termômetro ou infográfico de `scene_kit3d`.

## Checklist prático por shot
1. Leia `desc`/`kind` no `timeline.json` e o que a voz diz naquele trecho.
2. Nas cenas com bonequinhos, importe `clay_bonequinho_v1` (`library/3d/characters`) e abra com `setup_bonequinho_scene()`: massinha original, limpa, colorida e macia, cor `Standard` e luz macia. A sala original pode ser desligada com `living_room=False` para montar outro cenário colorido. Varie paleta e props; não aplique texturas realistas nos bonequinhos. Para outras cenas, `studio_shot('hot'|'cool'|'studio')` continua disponível.
3. Câmera sempre se movendo a 30 fps (`cam_look` + `CS.move_camera`). Registre todo movimento/aparição com `EV`/`EVF`.
4. Personagem clay aterrado em z=0, olhos com brilho, respiração/idle. Sem humano de blocos.
5. Corte transversal só da anatomia, do efeito ou do fenômeno — **nunca** do produto.
6. Shot do produto real (~75%): `real_product(...)` ou `hero_photo(...)` com a foto original.
7. Defina `def s_cover():` com composição própria para a capa dedicada (`docs/CAPA_PADRAO.md`).
8. Remova todos os `TODO_AGENT`, valide com `factory blender <slug>` (roda `tools/audit-3d-scene.py`) e inspecione frames `--test`, inclusive `s_cover:1`.
9. Render completo: `720x1280`, `6` amostras, `OIDN`, `--existing skip`. RunPod só nas GPUs econômicas padrão.

**Bonequinhos simples de massinha (desde 30/12/2026, 15:21 BRT):** cenas novas usam `char_clay_bonequinho_v1` com movimentos simples, suaves e com propósito (`anim_bonequinho_motions_v1`), alternando com closes 3D explicativos e executando `contracts/acting-map.json` v2.0. Gere uma prévia curta em movimento antes do render completo.
