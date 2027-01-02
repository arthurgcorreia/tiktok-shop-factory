# Estilo: `orgao-objeto-personificado` — Órgão ou Objeto Personificado (1ª Pessoa)

- **Status Blender:** `needs_components` (requer `char_clay_organ_rig_v1` para reuso rápido; `prop_boca_chiclete_v1` já existe para boca)
- **Motor:** 100% Blender 3D

## Descrição visual
Um órgão, parte do corpo ou objeto do cotidiano (boca/gengiva desesperada, dente, estômago/intestino, pé ressecado, cabelo/couro cabeludo) ganha rosto expressivo e rig esquelético completo em massinha, falando ou reagindo em primeira pessoa ao perrengue. Gancho visual imediato no segundo 0–2.

## Quando usar
- **Categorias:** higiene bucal, skincare, cabelo, intestino/probióticos, pés/calos, limpeza doméstica.
- **Tipo de história:** "socorro, olha o que ele fez comigo" — o órgão/objeto sofre a dor diretamente e implora pela solução, culminando na foto oficial do produto e CTA gritada desesperada.

## Requisitos no Blender
- **Existentes:** `prop_boca_chiclete_v1`, `char_clay_bonequinho_v1` (para planos do dono/humano), `anim_camera_moves_v1`, `mat_real_product_card_v1`.
- **A construir antes de uso pleno:**
  - `char_clay_organ_rig_v1`: rig esquelético paramétrico (`ARMATURE` + `pose.bones`) adaptável a órgãos/objetos de massinha com mandíbula/boca, olhos, pálpebras, sobrancelhas e braços curtos para gesticular.

## Iluminação, câmera e ritmo
- **Iluminação:** dramática de 3 pontos (Key marcando a expressão de pânico, Rim recortando o órgão/objeto do fundo).
- **Câmera:** abre em close-up chocante (0–2 s) → corta para plano aberto mostrando o humano na situação real antes de **15 s** → alterna entre micro (órgão) e macro (humano + produto real).
- **Ritmo:** cortes de **1,2–2,4 s**, alta expressividade vocal e facial.

## Referências
- Referência TikTok Shop aprovada pelo Arthur: https://vt.tiktok.com/YSJpMqqnq9/ ("boca desesperada")
- `deliveries/enxaguante-royal-echo-id-3d-v2`

## Riscos e como evitar
- **Animar o órgão só mexendo o objeto inteiro (robótico):** violaria a regra 2.0.8! Todo órgão/objeto personificado que atua como ser vivo precisa de `ARMATURE` e keyframes em `pose.bones`.
- **Repetir o mesmo zoom no órgão e no humano:** proibido pela regra 2.0.7; variar sempre tipo e direção de câmera.
