# Personagens Base (`library/3d/characters/`)

Corpos e cabeças estilizados paramétricos. Ver `../README.md` para o plano de `char_human_base_v1`.
O bonequinho simples de massinha voltou como elenco padrão. Continuam proibidos: bonecos stock/rigados externos, `character_v2`, Snow/Rain, Rocketbox, os humanos reprovados do lençol v1 e humanos de blocos (ver `AGENTS.md` › 2.0.4).

## Elenco padrão (desde 30/12/2026, 15:21 BRT): `char_clay_bonequinho_v1`
Bonequinho simples, liso e arredondado de massinha, no estilo de `corda-pular-3d-v1`, `ref-7705289827498904852-3d-v1` (Kokeshi), `kit-shakan-bodysplash-3d-v1` e `kit-dermachem-acido-salicilico-3d-v1`. Variantes de cabelo, barba, roupa, pele e cores; movimentos suaves com easing (`animate_idle`, `animate_blink`, `animate_head_turn`, `animate_nod`, `animate_wave`, `animate_arm_to`, `animate_hop`, `animate_pop_in`). Sem lip-sync, mocap ou realismo Pixar.

**Visual dos bonequinhos (prioridade):** Massinha original, limpa, colorida, fosca e macia (`clay3d.clay`), como em `corda-pular-3d-v1` e no Kokeshi. Preserve os materiais do componente: não aplique texturas realistas, micro-relevo ou `cinematic_craft_v1` nos bonequinhos. Use `setup_bonequinho_scene()` de `clay_bonequinho_v1` (Cycles, cor `Standard`, luz de estúdio macia original e cenário colorido), variando as cores e os objetos do cenário. Outros cenários e objetos podem ter texturas discretas, sem mudar esse visual.

Uso: `BQ.setup_bonequinho_scene(frames=90)` cria a cena iluminada; `BQ.build_bonequinho(variant=...)` cria o personagem. O componente porta diretamente o código original de corda-pular, Kokeshi e Dermachem. `moca_dermachem` é o busto original do Dermachem e aceita mudanças de cor e pele. Confira cada variante de frente e em 3/4; o aceno abre o braço para fora do corpo.
