# FORMATO 3D PADRÃO — Historinhas Originais + Biblioteca de Componentes (desde 29/12/2026)

> **Desde 29/12/2026 (22:46 BRT, decisão do Arthur):** toda produção padrão é **100% 3D no Blender**, com a cadência atualizada em 31/12/2026 (13:43 BRT) para **3 vídeos por dia** no app. Os vídeos prontos ficam no app e o **Arthur posta sozinho**; **nunca poste automaticamente**. Paramos de copiar a referência viral cena a cena: cada vídeo conta uma **historinha original** com personagens com personalidade vivendo uma situação cotidiana que todo mundo reconhece, montada sobre a biblioteca paramétrica `library/3d/`.
> **Elenco (atualizado em 30/12/2026, 15:21 BRT, decisão do Arthur):** o padrão são os **bonequinhos simples de massinha** (`char_clay_bonequinho_v1`), o estilo dos vídeos que mais deram certo. Continuam fora: Snow/Rain (`char_studio_human_v1`), Rocketbox, `man-rigged.glb`, `human-muscles-rigged.glb`, Grab3D, `character_v2`, humanos de blocos e os humanos estilizados reprovados do lençol v1. Ver `AGENTS.md` › 2.0.4.
> **Produto real (24/12/2026):** PROIBIDO recriar ou modelar o produto em código (Blender) e PROIBIDO inventar peças internas do produto. Sempre que o produto aparecer (cena 3D ou capa), use APENAS imagens oficiais originais do produto exato (PROIBIDO vídeo de terceiro/vendedor no 3D) dele (de múltiplas fontes). Ver `AGENTS.md` › 2.1.

## 1. Papel da referência viral (carrinho laranja do TikTok Shop, mais de 10.000 curtidas verificadas e animação 3D ou 2D)
- Use `scripts/garimpo_videos_ia.py --min-likes 10000 --prefer-format 3d` ou um link enviado pelo Arthur. **Toda referência** precisa ter o **carrinho laranja do TikTok Shop**, **mais de 10.000 curtidas verificadas** e ser **animação 3D ou 2D** como as nossas (bonequinhos de massinha, objetos com rosto, closes explicativos ou infográficos animados). **Descarte vídeos com pessoas reais filmadas.** Views são apenas informativas.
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
- **Visual dos bonequinhos (prioridade):** Massinha original, limpa, colorida, fosca e macia (`clay3d.clay`), como em `corda-pular-3d-v1` e no Kokeshi. Preserve os materiais do componente: não aplique texturas realistas, micro-relevo ou `cinematic_craft_v1` nos bonequinhos. Use `setup_bonequinho_scene()` de `clay_bonequinho_v1` (Cycles, cor `Standard`, luz de estúdio macia original e cenário colorido), variando as cores e os objetos do cenário. Outros cenários e objetos podem ter texturas discretas, sem mudar esse visual.
- **Câmera viva e edição dinâmica:** câmera sempre em movimento (30 fps), ângulos variados, cortes a cada 2–3 s, cor `Standard`, luz de estúdio original e macia nas cenas com bonequinhos.
- **Áudio impecável:** roteiro multi-voz (1–3 vozes, `narrationPlan` + `voiceSegments` com emoção e entonação linha a linha, ElevenLabs `eleven_v4`), **SFX em toda animação/movimento** e música no mix.
- **Render econômico:** RunPod GPU econômica (RTX 3070 primeiro, Community Cloud primeiro, encerrar pod após uso), `720x1280`, `6` amostras, `OIDN`, `--existing skip`.
- **Capa dedicada:** `s_cover()` + `docs/CAPA_PADRAO.md`, produto em foto original real, título legível fora do rosto, `cover.jpg` ≤ 300 KB.

## 5. PADRÃO ATUAL: bonequinhos simples de massinha (desde 30/12/2026, 15:21 BRT)
- O Arthur decidiu voltar aos **bonequinhos simples de massinha** (`Usa os bonequinhos mesmo, que fica mais suave`). Isso substitui a regra das 14:40 (`sem humanos atuando`). Ver `AGENTS.md` › 2.0.4.
- Elenco padrão: `char_clay_bonequinho_v1` (`library/3d/characters/clay_bonequinho_v1.py`), com variantes de cabelo, barba, roupa, pele e cores, e movimentos suaves com easing (`anim_bonequinho_motions_v1`).
- `story.json`: `castFormat: "clay_bonequinhos"` (ou `mixed_bonequinhos`) e `subjectKind: "clay_bonequinho"` nos bonequinhos, usando `char_clay_bonequinho_v1`.
- Formato: narração conduzindo, curiosidade/explicação ou situação identificável, planos curtos misturando o bonequinho com closes 3D explicativos, movimento simples, suave e com propósito. Sem exigir lip-sync, mocap ou realismo Pixar.
- Continuam fora: Snow/Rain, Rocketbox, `man-rigged.glb`, `human-muscles-rigged.glb`, Grab3D, humanos de blocos, `character_v2` e os humanos estilizados reprovados do lençol v1.
- Mapa de atuação isolado e leve (`acting-map.json` v2.0), prévia curta antes do render completo e revisão final `/watch` continuam obrigatórios.

## Câmera obrigatória em todo plano (desde 01/01/2027, 16:00 BRT — regra permanente)
- Todos os vídeos são **100% 3D no Blender** (2D e outros formatos aposentados).
- Nenhuma cena pode ficar com câmera parada ou travada. Todo beat de `contracts/acting-map.json` deve planejar `camera` (`effect`, `target`, `tStart`, `tEnd`, `purpose`, `easing`) e executá-lo com `anim_camera_moves_v1` (`library/3d/animations/camera_moves_v1.py`). Movimento suave, intencional e sem tremor enjoativo.

## Feedback do Arthur em 01/01/2027 (AGENTS.md › 2.0.6)
- O Arthur descartou `lencol-colchaz-casal-3d-v2` e pediu para manter o padrão atual. Não use nem recrie os humanos detalhados Snow/Rain (`char_studio_human_v1`), outros rigs humanos detalhados com pele/tecidos PBR e atuação facial complexa, ou os humanos estilizados da v1 (`char_stylized_human_v1/v2`). Todo humano é o bonequinho simples, liso e arredondado de massinha `char_clay_bonequinho_v1`, com movimento suave e cenário claro e colorido. Histórias de casal e humor malicioso TikTok-safe continuam permitidos.
- Copie `contracts/story.json` e `contracts/acting-map.json` para a entrega nova. `tools/validate-story.py` e `tools/validate-delivery.py` bloqueiam o padrão rejeitado; confira também os frames na prévia e no `/watch`.
- Ao refazer um vídeo, mantenha o nome-base e incremente `-vN`; declare no `deliverable.json` novo `"replaces": ["<slug-anterior>"]`. Se o nome mudar, esse campo é obrigatório; use `"replaces": []` se for um vídeo independente.
- Depois de publicar e verificar a nova versão no app, rode obrigatoriamente `python scripts/retire_superseded.py --slug <nova-versão> --apply --attempts 6 --delay 10`. O script só retira as versões anteriores não postadas depois de conferir vídeo e capa no app. Não apague arquivos, não altere vídeos postados e não grave a retirada como feedback do Arthur.
