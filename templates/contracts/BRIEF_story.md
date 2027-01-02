# BRIEF — Contrato de Historinha 3D Original (`contracts/story.json`)

Desde **29/12/2026** (decisão do Arthur), toda produção 3D padrão parte de uma **historinha original** planejada em `work/<slug>/contracts/story.json` (schema em `templates/contracts/story.schema.json`) **antes** de escrever o roteiro falado ou abrir o Blender.

## Por que existe
- **Fim do copia e cola:** a referência viral do TikTok (carrinho laranja do TikTok Shop, mais de 10.000 curtidas verificadas e animação 3D ou 2D) serve **apenas** para escolher um produto comprovadamente vencedor e entender a dor/uso do público. Não copiamos as cenas da referência.
- **Identificação real ("caraca, isso acontece comigo"):** criamos personagens com personalidade vivendo uma situação cotidiana universal que todo mundo reconhece, com o **produto real** entrando como a solução natural da história.
- **Biblioteca viva (`library/3d/`):** antes de modelar qualquer coisa, mapeamos todos os componentes e sub-componentes necessários, reutilizamos o que já existe no `library/3d/registry.json` e planejamos as peças faltantes já com **2+ variantes reutilizáveis**.

## Checklist obrigatório para `status: "ready"`
1. **`product`**: `referenceUrl` real do TikTok com `referenceLikes > 10000`, `referenceLikesVerified: true`, `referenceCart: true` e `referenceFormat` `3d` ou `2d` (`referenceViews` é opcional e informativo), dor clara, papel como solução e **mínimo 2 fontes reais** de foto/vídeo do produto exato (`modeledIn3D: false`).
2. **`situation`**: premissa original, universal e reconhecível (nada de nicho obscuro).
3. **`characters`**: cada personagem tem nome, personalidade marcante, lista de componentes da biblioteca (`library/3d`) e **`subComponents`** listando explicitamente como cada parte (olhos, boca, sobrancelhas, mãos, respiração, etc.) será animada — zero peças estáticas.
4. **`beats`**: mínimo 5 beats cobrindo `hook`, `escalation`, `product_solution` (com `productRealMedia: true`), `payoff` e `cta`. Cada beat tem movimento de câmera explícito, lista de `sfx` (som em toda animação/movimento) e `animatedSubComponents`.
5. **`memeEasterEggs`**: pelo menos 1 detalhe pequeno e bem-humorado que quem repara adora (ex.: estampa `67` / `six seven`, caneca ou pôster `farmando aura`, gírias atuais da internet BR). **Obrigatório `noDoubleEntendre: true`** — dentro do limite TikTok-safe (malícia leve e humor adulto permitido, sem conteúdo explícito/nudez) ou insinuação sexual.
6. **`componentMap`**: separa `reused` (IDs existentes em `library/3d/registry.json`) e `created` (peças novas que entram na biblioteca com `variantsPlanned` ≥ 2).
7. **`texturesAndLighting`**: define a luz e os materiais. Para bonequinhos, registre a massinha original limpa, colorida e macia (`clay3d.clay`) e a iluminação original macia (`setup_bonequinho_scene()`, cor `Standard`); cenário colorido. O campo existente `noFlatPlastic: true` continua sendo preenchido para compatibilidade, mas **não** pede textura realista nos bonequinhos.

## Validação automática
```bash
python3 tools/validate-story.py work/<slug>/contracts/story.json
```

## Elenco padrão: bonequinhos simples de massinha (desde 30/12/2026, 15:21 BRT)
- `castFormat` obrigatório em produção nova: `clay_bonequinhos` (padrão), `mixed_bonequinhos`, ou `stylized_animals`, `expressive_objects`, `mascots`, `explainer_3d`, `mixed_nonhuman` quando a história pedir.
- Cada bonequinho traz `subjectKind: "clay_bonequinho"` e usa o componente `char_clay_bonequinho_v1` (variantes de cabelo, barba, roupa, pele e cores). `subComponents` lista corpo, cabeça, olhos/piscada, boca simples, ombros e cotovelos e como cada um se move.
- Continuam fora: Snow/Rain, Rocketbox, `character_v2`, stock rigados, humanos de blocos e os humanos estilizados reprovados do lençol v1. `story.json` dentro de `deliveries/` continua válido.

## Regra 2.0.7
Declare cta.delivery = "grito_desesperado", cta.speaker com o personagem que grita, cta.line, cta.voice.intensity = grito, cta.voice.emotion assustado/desesperado, cta.voice.volume = mais_alto e cta.acting assustado/desesperado.

### Regra 2.0.8 — Seres vivos esqueléticos e fidelidade visual à narração
- Use componentes com `ARMATURE` real para seres vivos (`char_clay_bonequinho_v1`, `char_clay_dog_rigged_v1`).
- Cada situação ou ação escrita na narração precisa ter uma cena visual explícita que a mostre.
