# Rubrica de Qualidade Visual (inspeção de `qa/test/*.png`)

Antes de disparar o render completo, confira CADA frame de teste com esta lista:

| Critério | Reprovado (refazer shot) | Aprovado (padrão 3D v3) |
|---|---|---|
| Composição 9:16 | > 35% de céu/fundo liso vazio | Os 3 terços verticais preenchidos com diorama, personagem e efeito |
| Cenário | Personagem solto no chão chapado | Diorama completo (`diorama3d`) com profundidade, móveis, luz e props |
| Personagem | Olho chapado, pose morta, peça solta | Clay com catchlight, respiração/idle, patas ou pés no chão |
| Mecanismo | Caixa simples colorida | Corte da anatomia/efeito/fenômeno, nunca do produto |
| Materiais | Visual diferente dos bonequinhos originais ou textura realista sobre eles | Massinha original limpa, colorida e macia (`clay3d.clay`) |
| Iluminação | Tudo cinza e apagado | `setup_bonequinho_scene()`, cor `Standard`, luz macia e cenário colorido |
| Reveal do produto | Foto pequena perdida no espaço | `hero_photo` / foto original nítida no diorama preenchido |
| Capa (`s_cover`) | Frame cru com texto em cima | Composição própria, alto contraste, rosto livre e título na área segura superior |
| Cuidado legal/regras | Zero imagem IA; produto recriado/modelado em código ou com parte interna inexistente | 100% procedural no contexto + produto só pela foto original real recortada |

## Armadilhas comuns no Blender 4.5 Cycles CPU (6 amostras)
- Vidro com IOR/Transmission real gera ruído em 6 amostras → use `glass_mat` (Transparent + Principled via `LayerWeight`).
- Partículas pequenas demais (< 5% da largura) somem no mobile → exagere levemente a escala de gotas, moléculas, placas e faíscas.
- Deixe o canto inferior esquerdo livre no CTA para a seta animada apontando ao carrinho.

## Regra permanente de câmera (01/01/2027, 16:00 BRT)
- Todos os vídeos são obrigatoriamente **3D no Blender** (outros formatos aposentados).
- **Câmera nunca parada/travada:** cada beat em `contracts/acting-map.json` exige `camera` (`effect`, `target`, `tStart`, `tEnd`, `purpose`, `easing`), validado por `tools/validate-acting-map.py` e executado com `anim_camera_moves_v1` (`library/3d/animations/camera_moves_v1.py`). Efeitos elegantes e motivados (push-in, zoom punch, foco no personagem, pan/orbit/dolly-out/drift suave), nunca estáticos nem com tremor enjoativo.
