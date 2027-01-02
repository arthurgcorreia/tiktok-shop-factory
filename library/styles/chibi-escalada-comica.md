# Estilo: `chibi-escalada-comica` — Chibi Expressivo / Escalada Cômica

- **Status Blender:** `needs_components` (requer `expr_eyelids_rig_v1` e `light_three_point_rim_v1` para versão completa; pode usar `char_clay_bonequinho_v1` enquanto constrói os novos componentes)
- **Motor:** 100% Blender 3D

## Descrição visual
Personagem 3D estilizado de cabeça proporcionalmente maior, olhos grandes e **pálpebras + sobrancelhas muito articuladas** (meio fechadas = desconfiado/cansado; bem abertas = choque/descoberta), atuando por **contraste** ("segura parado e, na palavra-chave, muda tudo"). Cenários cotidianos bem cheios e reconhecíveis, com cores saturadas e iluminação de 3 pontos marcante.

## Quando usar
- **Categorias:** higiene bucal, desodorante, barba, sono, encontros, manchas/roupas, beleza.
- **Tipo de história:** erro bobo reconhecível em 6 s → personagem insiste no erro → escalada *Normal → Estranho → Absurdo* → todos ao redor levam a sério → virada com o produto real e CTA gritada desesperada.

## Requisitos no Blender
- **Existentes:** `char_clay_bonequinho_v1` (armature 21 ossos), `anim_camera_moves_v1`, `mat_real_product_card_v1`.
- **A construir antes de uso pleno:**
  - `expr_eyelids_rig_v1`: pálpebras superiores e inferiores rigadas com poses nomeadas (`wide_shock`, `half_closed_skeptical`, `squint_panic`).
  - `light_three_point_rim_v1`: preset paramétrico de 3 luzes (Key no rosto, Fill suave, Rim de recorte colorido atrás do personagem).

## Iluminação, câmera e ritmo
- **Iluminação:** 3 pontos obrigatórios em todos os planos; Rim forte para destacar o boneco no celular.
- **Câmera:** nunca repetir o mesmo ângulo duas vezes seguidas — alternar *Wide → Close → Extreme Close-Up (bem perto do rosto) → Top-Down (de cima) → Low-Angle (do chão)*. Trocar de cenário **antes de 15 s**.
- **Ritmo:** cortes rápidos de **1,0–2,0 s** (~30–45 planos em 45–55 s), sincronizados em timestamps por palavra; legendas de 1–3 palavras (branco = história, amarelo = palavra de impacto, vermelho = choque/CTA).

## Referências
- Vídeo 2: GeekedMurphy — *How to Make Viral 3D Geeked TikTok/Shorts Using Claude* (https://www.youtube.com/watch?v=ojbi1BGhkdA)

## Riscos e como evitar
- **Custo de render maior por ter mais planos:** renderizar prévia pequena/rápida (baixa amostra) antes do render final 1080x1920 no RunPod.
- **Personagem encoberto por prop ou boca mexendo sem fala:** rodar revisão no mudo antes do render final.
