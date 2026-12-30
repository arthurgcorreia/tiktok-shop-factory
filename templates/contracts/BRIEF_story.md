# BRIEF — Contrato de Historinha 3D Original (`contracts/story.json`)

Desde **29/12/2026** (decisão do Arthur), toda produção 3D padrão parte de uma **historinha original** planejada em `work/<slug>/contracts/story.json` (schema em `templates/contracts/story.schema.json`) **antes** de escrever o roteiro falado ou abrir o Blender.

## Por que existe
- **Fim do copia e cola:** a referência viral do TikTok (≥ 50.000 views reais) serve **apenas** para escolher um produto comprovadamente vencedor e entender a dor/uso do público. Não copiamos as cenas da referência.
- **Identificação real ("caraca, isso acontece comigo"):** criamos personagens com personalidade vivendo uma situação cotidiana universal que todo mundo reconhece, com o **produto real** entrando como a solução natural da história.
- **Biblioteca viva (`library/3d/`):** antes de modelar qualquer coisa, mapeamos todos os componentes e sub-componentes necessários, reutilizamos o que já existe no `library/3d/registry.json` e planejamos as peças faltantes já com **2+ variantes reutilizáveis**.

## Checklist obrigatório para `status: "ready"`
1. **`product`**: `referenceUrl` real do TikTok com `referenceViews >= 50000`, dor clara, papel como solução e **mínimo 2 fontes reais** de foto/vídeo do produto exato (`modeledIn3D: false`).
2. **`situation`**: premissa original, universal e reconhecível (nada de nicho obscuro).
3. **`characters`**: cada personagem tem nome, personalidade marcante, lista de componentes da biblioteca (`library/3d`) e **`subComponents`** listando explicitamente como cada parte (olhos, boca, sobrancelhas, mãos, respiração, etc.) será animada — zero peças estáticas.
4. **`beats`**: mínimo 5 beats cobrindo `hook`, `escalation`, `product_solution` (com `productRealMedia: true`), `payoff` e `cta`. Cada beat tem movimento de câmera explícito, lista de `sfx` (som em toda animação/movimento) e `animatedSubComponents`.
5. **`memeEasterEggs`**: pelo menos 1 detalhe pequeno e bem-humorado que quem repara adora (ex.: estampa `67` / `six seven`, caneca ou pôster `farmando aura`, gírias atuais da internet BR). **Obrigatório `noDoubleEntendre: true`** — dentro do limite TikTok-safe (malícia leve e humor adulto permitido, sem conteúdo explícito/nudez) ou insinuação sexual.
6. **`componentMap`**: separa `reused` (IDs existentes em `library/3d/registry.json`) e `created` (peças novas que entram na biblioteca com `variantsPlanned` ≥ 2).
7. **`texturesAndLighting`**: define mood de luz e texturas PBR reais para cenário e personagens (`noFlatPlastic: true`).

## Validação automática
```bash
python3 tools/validate-story.py work/<slug>/contracts/story.json
```

## Elenco sem humanos atuando (desde 30/12/2026, 14:40 BRT)
- `castFormat` obrigatório em produção nova: `stylized_animals`, `expressive_objects`, `mascots`, `explainer_3d` ou `mixed_nonhuman`.
- Cada item de `characters` traz `subjectKind`: `animal`, `object`, `mascot`, `explainer_element` ou `narrator_voice`. `subComponents` lista as partes desse sujeito (olhos, orelhas, rabo, corpo, peças móveis) e como cada uma se move.
- Proibido em produção nova: Rocketbox, Snow/Rain, humanos procedurais e qualquer humano atuando. `tools/validate-story.py` bloqueia. `story.json` dentro de `deliveries/` (entregas antigas) continua válido.
