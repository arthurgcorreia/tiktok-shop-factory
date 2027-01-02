# Estilo: `maquete-diorama-explicativo` — Maquete / Diorama 3D Explicativo (Cutaway)

- **Status Blender:** `ready` (pronto para uso com os dioramas já existentes + novos props modulares)
- **Motor:** 100% Blender 3D

## Descrição visual
Cenário em formato de **maquete/diorama 3D** ou corte anatômico/mecânico (*cutaway*) flutuante sobre base limpa, onde bonequinhos de massinha (`char_clay_bonequinho_v1`) demonstram e operam o processo físico passo a passo (camadas de pele, intestino/probiótico, língua/bactérias, folículo capilar, tecido/sujeira). Mostra o mecanismo real do problema sem nunca modelar o produto em 3D (o produto aparece só na foto oficial real).

## Quando usar
- **Categorias:** saúde, skincare, higiene bucal, suplementos/probióticos, pets (saúde), limpeza pesada, eletrônicos/gadgets com benefício técnico claro.
- **Tipo de história:** "por que isso acontece por dentro" + demonstração visual concreta do processo (nunca só um objeto girando parado).

## Requisitos no Blender
- **Existentes:** `char_clay_bonequinho_v1`, `prop_tongue_diorama_v1`, `prop_follicle_cutaway_v1`, `prop_pe_pele_diorama_v1`, `prop_gut_microbiome_v1`, `anim_camera_moves_v1`, `mat_real_product_card_v1`.
- **Melhorias opcionais recomendadas:** `set_diorama_pedestal_v1` (base modular com iluminação de estúdio 3 pontos) e `anim_universal_explainer_v1` (ciclos reutilizáveis: apontar, inspecionar, construir, comemorar).

## Iluminação, câmera e ritmo
- **Iluminação:** estúdio limpo de 3 pontos com sombras suaves e Rim destacando o contorno da maquete e dos bonequinhos.
- **Câmera:** abertura em plano isométrico/maquete → mergulho (*dolly-in* / *macro close-up*) na camada afetada → corte para reação do bonequinho → entrada limpa da foto oficial do produto. Mudar de visão/camada antes de **15 s**.
- **Ritmo:** cortes de **1,4–2,6 s**, cada etapa narrada correspondendo a uma transformação física visível na maquete.

## Referências
- Vídeo 3: Willian IA — *Como Criar Esses Vídeos 3D Virais com IA* (https://www.youtube.com/watch?v=3UbOzkPHcT4)
- `deliveries/probiotico-brightpet-caes-3d-v2`

## Riscos e como evitar
- **Animação preguiçosa (só girar o prop):** obrigatório animar o processo físico completo mencionado na narração (partículas saindo, camada limpando, absorção visível).
- **Modelar o produto por acidente:** proibido! O produto entra apenas via `mat_real_product_card_v1` com foto oficial real.
