# FORMATO 3D PADRÃO — Historinhas Originais + Biblioteca de Componentes (desde 29/12/2026)

> **Desde 29/12/2026 (22:46 BRT, decisão do Arthur):** toda produção padrão é **100% 3D no Blender**, na cadência de **5 vídeos por dia** no app. Paramos de copiar a referência viral cena a cena: cada vídeo conta uma **historinha original** com personagens com personalidade vivendo uma situação cotidiana que todo mundo reconhece, montada sobre a biblioteca paramétrica `library/3d/`.
> **Banimento permanente (25/12/2026):** rigs humanos profissionais de estúdio com expressões faciais (Blender Studio Snow/Rain CC-BY 4.0 via `char_studio_human_v1`) são autorizados e preferidos; continuam banidos apenas os ativos rejeitados (`man-rigged.glb`, `human-muscles-rigged.glb`, Grab3D, `character3d.py`, `character_v2.py`), proibido o boneco procedural Python antigo (`lib/blender/character3d.py`, `person`/`character_v2`) e proibido humano de blocos. Ver `AGENTS.md` › 2.2.
> **Produto real (24/12/2026):** PROIBIDO recriar ou modelar o produto em código (Blender) e PROIBIDO inventar peças internas do produto. Sempre que o produto aparecer (cena 3D ou capa), use APENAS imagens oficiais originais do produto exato (PROIBIDO vídeo de terceiro/vendedor no 3D) dele (de múltiplas fontes). Ver `AGENTS.md` › 2.1.

## 1. Papel da referência viral (≥ 50.000 views reais)
- Use `scripts/garimpo_videos_ia.py --prefer-format 3d` ou um link enviado pelo Arthur com **mínimo de 50.000 visualizações reais**.
- A referência serve para **escolher um produto vencedor** e entender a **dor real do público**, **nunca** para copiar o roteiro ou as cenas.
- O link da referência continua obrigatório no `card.json` (`referenceUrl`) para o Arthur abrir a cesta amarela na hora de postar.

## 2. Anatomia da Historinha Original (45–60 s alvo; aceito 25–90 s)
Antes de escrever o roteiro ou abrir o Blender, preencha `work/<slug>/contracts/story.json` (`templates/contracts/story.schema.json`) e valide com `python3 tools/validate-story.py`.

| Fase | Tempo típico | O que acontece |
|---|---|---|
| `hook` | 0–2 s | Abertura direta na situação universal que prende na hora (*"caraca, isso acontece comigo"*). Sem frase fixa (proibido `"Eu sei que você..."`), seguindo o padrão do que já deu certo (`analytics/GANCHOS.md`, `analytics/BASELINE.md`). |
| `setup` / `escalation` | 2–22 s | Personagem(ns) com personalidade real vivendo o perrengue do dia a dia. Troca de plano/câmera a cada 2–3 s. Inserção natural de **1+ easter egg sutil de meme BR** (ex.: estampa `67` / `six seven`, caneca `farmando aura`) — sempre discreto e com **com malícia leve TikTok-safe (adultos vestidos, sem conteúdo explícito)**. |
| `turning_point` | 22–32 s | A virada da história (alguém mostra a saída, ou o personagem descobre por que o jeito antigo falhava). Se houver explicação/corte transversal, é sempre da anatomia/fenômeno, **nunca** do produto. |
| `product_solution` | 32–46 s | O **produto real** entra como solução natural da historinha, **exclusivamente via fotos/vídeos originais reais** (`mat_real_product_card_v1` / recorte real de múltiplas fontes, zero modelagem 3D do produto). Prova social só se houver número real verificado. |
| `payoff` + `cta` | 46–58 s | Alívio/resultado satisfatório na vida do personagem + CTA natural para o carrinho laranja + pergunta leve para gerar comentários. |

## 3. Biblioteca de Componentes 3D (`library/3d/`)
Em vez de começar do zero a cada vídeo, toda cena 3D usa a biblioteca em código (`library/3d/registry.json`, API `tsf/library3d.py`):
1. **Mapear antes de modelar:** liste em `story.json > componentMap` todas as peças (`characters`, `hair`, `beards`, `eyebrows`, `clothes`, `accessories`, `props`, `sets`, `materials`, `expressions`, `animations`) e todos os **sub-componentes** de cada personagem.
2. **Reutilizar com variedade:** combine peças e variantes diferentes para que cada vídeo tenha personagens e cenários distintos (nunca clone o vídeo anterior).
3. **Criar para o futuro:** faltou uma peça? Crie em Python paramétrico com **≥ 2 variantes nomeadas**, registre em `library/3d/registry.json`, salve miniatura em `library/3d/previews/<id>.png` e rode `python3 tools/validate-3d-library.py`.

## 4. Padrão de Qualidade Técnica (régua mínima: `tapete-gelado-cachorro-3d-v1`)
- **Atuação natural, contida e planejada (`contracts/acting-map.json`):** antes de animar, rode a etapa isolada de planejamento (`tools/validate-acting-map.py`). Personagens têm vida natural (respiração sutil, piscadas, olhar travado sem virar, visemas distintos), nunca estáticos e **nunca em movimento constante/convulsivo** — quem fala faz 1–2 gestos claros nas ênfases e volta ao repouso; quem escuta fica calmo com reações sutis motivadas.
- **Texturas PBR em tudo:** proibido plástico liso. Use `mat_pbr` (com subsurface na pele), `mat_tile_floor`, `knit_clay`, madeira, metal escovado e mapas de rugosidade/bump.
- **Câmera viva e edição dinâmica:** câmera sempre em movimento (30 fps), ângulos variados, cortes a cada 2–3 s, `AgX Punchy`, luz de 3 pontos.
- **Áudio impecável:** roteiro multi-voz (1–3 vozes, `narrationPlan` + `voiceSegments` com emoção e entonação linha a linha, ElevenLabs `eleven_v4`), **SFX em toda animação/movimento** e música no mix.
- **Render econômico:** RunPod GPU econômica (RTX 3070 primeiro, Community Cloud primeiro, encerrar pod após uso), `720x1280`, `6` amostras, `OIDN`, `--existing skip`.
- **Capa dedicada:** `s_cover()` + `docs/CAPA_PADRAO.md`, produto em foto original real, título legível fora do rosto, `cover.jpg` ≤ 300 KB.

## 5. NOVO PADRÃO: histórias SEM humanos atuando (desde 30/12/2026, 14:40 BRT, decisão do Arthur)
- **Blender, sem IA generativa, sem humanos atuando.** Rocketbox, Snow/Rain e humanos procedurais estão aposentados para produções novas (a prévia Rocketbox ficou dura e estranha). Entregas antigas continuam válidas.
- **Quem conta a história:** animais estilizados, objetos expressivos, mascotes ou cenas explicativas (corte transversal da anatomia/fenômeno, mecanismos, causa e efeito), com narração ou vozes dos personagens. `story.json` declara `castFormat` e cada personagem declara `subjectKind`.
- **Como se move:** câmera, física, *squash and stretch*, rigs simples e simpáticos, transformações. Evite depender de atuação humanoide complexa ou lip-sync preciso; boca simples e expressão por olhos, orelhas, postura e corpo.
- **Mapa de movimento isolado (`acting-map.json` v2.0):** antes de animar, em contexto limpo, planeje o que cada sujeito faz em cada beat, inclusive quem não fala, com técnica, tempo e motivo. Movimento natural e com propósito, sem tremor.
- **Portões:** `validate-story.py`, `validate-acting-map.py`, `check-3d-acting-and-grounding.py` (sem exigir ossos humanos), **prévia curta** em movimento antes do render completo e revisão final `/watch`.
- **Mantidos:** produto só em imagens oficiais originais (PROIBIDO recriar ou modelar o produto em código), benchmark https://www.instagram.com/reel/DhahZh3h7YT/, zero risada ElevenLabs, `clean-narration-audio.py`, humor TikTok-safe, biblioteca `library/3d/`, economia de tokens.
