# Rubrica de Qualidade Visual (inspeção de `qa/test/*.png`)

Antes de disparar o render completo, confira CADA frame de teste com esta lista:

| Critério | Reprovado (refazer shot) | Aprovado (padrão 3D v2) |
|---|---|---|
| Composição 9:16 | > 35% de céu/fundo liso vazio | Os 3 terços verticais preenchidos com cenário, arco luminoso ou partículas |
| Cenário | 2 bonecos soltos no chão chapado | Ambiente completo (`env_*`) com profundidade, móveis, luz e props |
| Personagem | Sem pernas, braço descolado, olho chapado | `character_v2` inteiro, juntas suaves, mãos com dedos, pálpebras e expressão clara |
| Mecanismo | Caixa simples colorida | Corte transversal com ≥ 4 subcomponentes + fluxo/pistão + `gauge_3d` ou `magnifier_ring_3d` |
| Materiais | Plástico liso uniforme | `clay_textured`, `tile_mat`, `wood_mat`, `metal_mat`, `glass_mat` |
| Iluminação | Tudo plano e lavado | `lighting_preset` com contraste quente/frio e rim light recortando a silhueta |
| Reveal do produto | Foto pequena perdida no espaço | `hero_product_stage` com foto real nítida, ≥ 45% da altura, arco luminoso + props temáticos |
| Capa (`s_cover`) | Frame cru com texto em cima | Composição própria, alto contraste, rosto livre e título na área segura superior |
| Cuidado legal/regras | Zero imagem IA; duplo sentido em menor; produto recriado/modelado em código ou com parte interna inexistente | 100% procedural no contexto + produto só pela foto original real recortada; personagens de alusão claramente adultos |

## Armadilhas comuns no Blender 4.5 Cycles CPU (6 amostras)
- Vidro com IOR/Transmission real gera ruído em 6 amostras → use `glass_mat` (Transparent + Principled via `LayerWeight`).
- Partículas pequenas demais (< 5% da largura) somem no mobile → exagere levemente a escala de gotas, moléculas, placas e faíscas.
- Deixe o canto inferior esquerdo livre no CTA para a seta animada apontando ao carrinho.
