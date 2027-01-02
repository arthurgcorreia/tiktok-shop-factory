# AGENTS.md — regras ÚNICAS para qualquer agente de código

Operação para qualquer IA (Claude, Grok, Gemini/Antigravity, Codex): [orchestrator/README.md](orchestrator/README.md). Comece por essa pasta; a `main` é a fonte da verdade.

Vale para Grok Bot, Claude Code, Gemini (Antigravity/Hydrogen), Cursor e qualquer outro agente. **Desde 25/12/2026 (15:44 BRT, pedido do Arthur) o `AGENTS.md` é o ÚNICO arquivo padrão de regras do projeto**: `CLAUDE.md`, `GEMINI.md` e `.cursor/rules/00-agents.mdc` (cópias integrais deste arquivo) foram removidos, e o guard bloqueia a volta deles ou de qualquer outro arquivo paralelo de regras (`GEMINI.md`, `.cursorrules`, `.windsurfrules`...). **Edite só este arquivo.** `python scripts/sync_agent_docs.py` agora só espelha os comandos `docs/commands/{2d,3d}.md` em `.claude/commands/`. Os comandos `/3d` e `/2d` ficam em `.claude/commands/` (Claude Code) e `docs/commands/` (qualquer outra IA).

Dono: Arthur Gonçalves (perfil TikTok "Faro de Produtos"). Tudo em **português do Brasil**: docs, commits, mensagens e respostas. Fuso: America/Sao_Paulo.

## 0. Regra de entrega (inegociável)
**Toda implementação nova só conta como entregue depois de commitada E enviada (push) ao GitHub** (`github.com/arthurgcorreia/tiktok-shop-factory`, branch `main`) com mensagem de commit descritiva em pt-BR (o quê + por quê). Sem push = não entregue. Detalhes em `CONTRIBUTING.md`.
- Nunca commitar segredos (`.env`, chaves ElevenLabs/RunPod/Vercel/TikTok, `GH_FACTORY_TOKEN`, `FACTORY_QUEUE_TOKEN`). Rode `python scripts/secret_scan.py` antes do commit.
- Nunca commitar `work/`, `.venv/`, `.tools/` (Blender), frames, vídeos de referência baixados ou renders.
- Antes de commitar: `python -m unittest discover -s tests` e `python -m unittest discover -s runpod/tests` passando.
- Depois de clonar: `git config core.hooksPath .githooks` (ou `bash scripts/install-hooks.sh`). Os hooks `pre-commit` e `pre-push` rodam o secret scan, o guard de paridade das instruções e a validação das entregas modificadas. O GitHub Actions `.github/workflows/factory-guards.yml` repete os mesmos guards em push/PR na `main`.

### Entrega de vídeo (5 passos obrigatórios — sem pular nenhum)
Vídeo que não está no app não existe para o Arthur. Uma entrega de vídeo só está **PRONTA** quando TODOS estes 5 passos foram concluídos:
1. **QA passou de verdade**: `tools/validate-deliverable.mjs` e `tools/audio-qa.py` sem falhas (`factory qa <slug>` exit 0) **e** `tools/video-qa.py` com 0 falhas no master, no `video-web.mp4` e na `cover.jpg` **e** `tools/visual-reference-qa.py` exit 0, mais a revisão visual shot a shot da seção 12.
2. **Copiar para `deliveries/<slug>/` e registrar o gancho**: copie `work/<slug>/app/` (`video-web.mp4` até 8 MB, `cover.jpg`, `card.json`) mais `work/<slug>/deliverable.json` para `deliveries/<slug>/` no repo `tiktok-shop-factory` (nunca copie o master `video.mp4` grande nem nada de `work/`). O `card.json` leva a legenda e o `referenceUrl` do vídeo de referência do TikTok. Se o vídeo reutilizar um som do TikTok, grave também `audioUrl` (e, se souber, `audioLabel`) no `deliverable.json` e no `card.json`. Se o `.gitignore` bloquear `.mp4` ou `.jpg`, use `git add -f deliveries/<slug>/` **só** nessa pasta. No mesmo passo, acrescente o gancho falado e a legenda desta entrega em `analytics/GANCHOS.md` e `analytics/ganchos.json` (não reescreva entradas antigas). Em toda entrega 3D nova, copie também `work/<slug>/contracts/story.json` e `work/<slug>/contracts/acting-map.json` para `deliveries/<slug>/contracts/`; ao refazer um vídeo, declare `replaces` no `deliverable.json` conforme a seção 2.0.6.
3. **Commit e push na `main`**: rode `git pull --rebase origin main` antes, faça o commit em pt-BR e `git push origin main`. Sem push, não conta.
4. **Fechar na fila**: marque o item na fila com o slug: `factory queue done <id> --slug <slug>` (se o vídeo não veio da fila, crie e assuma o item primeiro com `factory queue add` + `claim`).
5. **Comprovar ao Arthur**: no fim, mostre o **hash do commit** e o caminho **`deliveries/<slug>/`**.

**Antes de dar a entrega como concluída:** confirme que o vídeo e a capa estão no app e rode `python scripts/retire_superseded.py --slug <slug> --apply --attempts 6 --delay 10` para retirar as versões anteriores ainda não postadas (seção 2.0.6).


**Publicação automática no app PWA:** toda entrega em `deliveries/<slug>/` na `main` dispara automaticamente `.github/workflows/publish-app.yml`, que valida a pasta, atualiza `deliveries/index.json` e sincroniza imediatamente o app único e universal (`github.com/arthurgcorreia/tiktok-shop-app` → `https://tiktok-shop-app-eta.vercel.app`) — funcionando igualmente para Grok Bot, Antigravity (nuvem) e execuções locais, sem depender de vigia externo. Sem separar por IA, sem dono e sem prioridade. Em entregas de vídeo normais, **não mexa no código do app nem faça deploy manual na Vercel**.

## 0.1 Orquestrador, GitHub e worktree (obrigatório desde 15/12/2026)

Este repo é um **orquestrador de agentes**. A thread que recebe o pedido do Arthur é o orquestrador: ela não implementa no checkout principal. Ela escolhe o papel, abre um worktree, despacha o agente certo e só integra na `main` depois de conferir.

**GitHub é a única fonte que o outro agente enxerga.** O Antigravity lê `github.com/arthurgcorreia/tiktok-shop-factory` na `origin/main`, não o disco local de outra sessão. Regra, código ou entrega sem `git push` não existe para ele. Antes de despachar: `git fetch origin`. A tarefa só termina com a mudança em `origin/main`.

**Worktree sempre**, para um agente não sujar o trabalho do outro:

```bash
git fetch origin
git worktree add .worktrees/<papel>-<assunto> -b agente/<papel>/<assunto> origin/main
```

- Pasta `.worktrees/` (no `.gitignore`). Confirme com `git check-ignore -q .worktrees` antes de criar.
- Um worktree por tarefa. Proibido editar o checkout principal. Proibido dois agentes no mesmo worktree.
- O `.env` não vai junto. Copie o `.env` do checkout principal para o worktree só no disco. Nunca commite.
- O `work/` de cada worktree é separado. O agente só mexe no `work/<slug>` da tarefa dele.
- O agente commita na branch `agente/<papel>/<assunto>` e faz `git push -u origin` dessa branch.
- O orquestrador confere, faz o merge na `main` (`git pull --rebase origin main` antes), `git push origin main` e remove o worktree (`git worktree remove`).

### Onde cada agente trabalha (obrigatório desde 16/12/2026)

- **Antigravity (Gemini) faz TODO o trabalho dele, render incluso, exclusivamente na nuvem dele** (o ambiente de nuvem do próprio Antigravity). **Nunca** no PC local do Arthur e **nunca** no RunPod. Ele puxa a `origin/main`, produz, renderiza com `factory render <slug> --backend local-cpu` no ambiente de nuvem dele e devolve por branch + push.
- **Grok Bot** trabalha na nuvem dele (o box do Grok Bot): desde 18/12/2026 o **RunPod GPU é o padrão permanente** dos renders 3D (desde 23/12/2026 com a fila de GPUs econômicas, RTX 3070 primeiro); o Blender local-cpu no box do Grok Bot fica **apenas como fallback** (RunPod indisponível, sem `RUNPOD_API_KEY` ou falha), como diz a seção 8.
- O PC do Arthur não é máquina de produção de nenhum agente.

### Papéis

O orquestrador despacha um destes. O agente não troca de papel no meio da tarefa.

| Papel | Faz | Não faz |
|---|---|---|
| orquestrador | recebe o pedido, abre o worktree, despacha, confere, merge na `main`, push, fecha a fila | não preenche contrato, não edita cena, não commita no checkout principal |
| pesquisa | `factory blueprint <slug>`, `contracts/research.json` e `factory research <slug>` | roteiro, cena, render |
| roteiro | `contracts/script.json` (com `narrationPlan`) e `factory script <slug>` | blender, render |
| cenas | `blender/*_3d.py`, `factory blender`, `factory render --test` | render completo, outro slug |
| render | `factory render <slug>` (um só escritor em `frames/`) | editar regra, segundo render no mesmo `frames/` |
| audio | `factory voice`, `sfx`, `mix` | cena, regra |
| entrega | `factory qa`, copiar `deliveries/<slug>/`, commit do vídeo, `factory queue done` | código do app, deploy na Vercel |
| regras | `AGENTS.md`, docs, `python scripts/sync_agent_docs.py`, testes | produzir vídeo |

O despacho diz, por escrito: papel, caminho do worktree, branch, slug ou pedido, e "só trabalhe aí; push da branch; não toque no checkout principal". Operação da fila: `docs/GEMINI_ANTIGRAVITY.md`.

## 1. O que é
Um CLI (`factory`) que recebe um link de vídeo viral do TikTok (carrinho laranja do TikTok Shop, mais de 10.000 curtidas verificadas e animação 3D ou 2D, usado para escolher um produto vencedor e entender a dor do público) **ou** um pedido de vídeo original, e produz uma **historinha original em 3D (Blender)** com personagens expressivos vivendo uma situação cotidiana que todo mundo reconhece, com o produto real entrando como solução — montada sobre a nossa **biblioteca paramétrica de componentes 3D (`library/3d/`)**, pronta para o app (PWA) do Arthur: vídeo para salvar, capa para salvar, legenda + hashtags e o link do vídeo de referência do TikTok. Desde **29/12/2026 (22:46 BRT)** toda produção padrão é **100% 3D**; desde **31/12/2026 (13:43 BRT)** são **3 vídeos por dia** no app; 2D (`/2d`) e edições (Aura Drop / Surpresa) só acontecem quando o Arthur pedir explicitamente. Fluxo e comandos: `README.md`. Contratos agente↔CLI: `docs/CONTRATOS.md`. Comandos universais: `/3d` e `/2d` (`docs/commands/`).

## 2.0 Produção padrão: 100% 3D, historinhas originais e biblioteca de componentes (desde 29/12/2026, 22:46 BRT, pedido do Arthur)

A decisão anterior de copiar cena a cena a referência viral (28/12/2026) e o lote de 13 vídeos/dia (3 3D + 5 Aura Drop + 5 Surpresa) ficam **substituídos para o 3D** pelo padrão abaixo:

- **100% 3D (Blender), 3 vídeos por dia no app:** toda geração diária e todo pedido novo sem formato explícito sai em **3D** (`/3d`). Desde 31/12/2026 (13:43 BRT), a meta diária é **3 vídeos 3D por dia** no app (02:00, 03:30 e 05:00 BRT), priorizando qualidade, retenção e aprendizado rápido. Os vídeos prontos ficam no app e o **Arthur posta sozinho**; **nunca poste automaticamente**. O modo 2D (`/2d`, seção 10) e os formatos de edição Aura Drop / Surpresa (seção 2.5) ficam pausados na rotina e só rodam sob pedido explícito do Arthur.
- **Pare de copiar a referência — conte uma historinha original identificável:** a referência viral do TikTok (piso inegociável de **mais de 10.000 curtidas verificadas e animação 3D ou 2D** via `garimpo_videos_ia.py`) serve **apenas** para escolher um produto comprovadamente vencedor e entender a dor/uso real do público, **nunca** para dar copia e cola nas cenas. Crie uma **historinha original** com personagens com personalidade vivendo uma situação universal do dia a dia que todo mundo reconhece (*"caraca, isso acontece comigo"*), onde o **produto real** entra naturalmente como a solução do problema.
- **Planejamento obrigatório antes de modelar (`contracts/story.json`):** preencha e valide `work/<slug>/contracts/story.json` (`templates/contracts/story.schema.json`, `templates/contracts/BRIEF_story.md`, `python3 tools/validate-story.py`) com: premissa identificável, personalidades dos personagens, beats da história, entrada do produto real, easter eggs de meme, plano de texturas/iluminação e mapa completo de componentes (`reused` + `created`). O `factory blueprint` / `contracts/reference-blueprint.json` continua disponível para estudo de produto/dor e para pedidos explícitos em 2D.
- **Biblioteca reutilizável de componentes 3D em código (`library/3d/`):** construa e evolua continuamente a biblioteca paramétrica Python/Blender em `library/3d/` (manifesto `library/3d/registry.json`, API `tsf/library3d.py`, validador `tools/validate-3d-library.py`):
  - Categorias: `characters` (corpos e rostos base variados), `hair`, `beards`, `eyebrows`, `clothes`, `accessories`, `props`, `sets`, `materials`, `expressions` (olhos, pálpebras, visemas) e `animations` (poses, loops e câmera).
  - Em **todo vídeo 3D**: (a) mapeie todos os componentes e **sub-componentes** necessários (olhos, pálpebras, boca, sobrancelhas, mãos, respiração, props) — **atuação natural, contida e com propósito — nunca estáticos nem em movimento constante/convulsivo**; (b) reutilize o que já existe na biblioteca variando combinações e parâmetros para cada vídeo ter personagens e clima próprios; (c) crie as peças faltantes já **parametrizadas com ≥ 2 variantes reutilizáveis**, registre em `library/3d/registry.json` (id, tags, params, variants, previewThumbnail, usedInVideos) e valide com `python3 tools/validate-3d-library.py`.
- **Qualidade visual, texturas, movimento e easter eggs de meme:**
  - **Visual dos bonequinhos (prioridade):** Massinha original, limpa, colorida, fosca e macia (`clay3d.clay`), como em `corda-pular-3d-v1` e no Kokeshi. Preserve os materiais do componente: não aplique texturas realistas, micro-relevo ou `cinematic_craft_v1` nos bonequinhos. Use `setup_bonequinho_scene()` de `clay_bonequinho_v1` (Cycles, cor `Standard`, luz de estúdio macia original e cenário colorido), variando as cores e os objetos do cenário. Outros cenários e objetos podem usar texturas discretas de `clay_studio3d` ou `library/3d/materials/`, sem mudar esse visual.
  - **Câmera e edição vivas:** movimentos dinâmicos de câmera a 30 fps, cortes rítmicos a cada 2–3 s, SFX em todo movimento/animação (seção 4) e música no mix.
  - **Pequenos detalhes de meme (easter eggs):** inclua pelo menos 1 detalhe sutil e bem-humorado que quem repara comenta (ex.: estampa de camiseta, caneca, pôster ou adesivo com memes/gírias atuais da internet BR como `"67"` / `"six seven"` ou `"farmando aura"`). Sempre pequeno, de bom gosto e com **zero duplo sentido**, leve safadeza ou insinuação sexual.
- **Referência de qualidade técnica 3D:** `tapete-gelado-cachorro-3d-v1` (cujo cachorro já foi semeado em `library/3d/` como `char_quadruped_dog_v1`) continua sendo a régua mínima de acabamento (luz, material, câmera viva, profundidade, foto real, QA).
- **Descoberta de referências:** `python3 scripts/garimpo_videos_ia.py --out-dir /workspace/garimpo-ia --max-videos 20 --prefer-format 3d` (seção 2.3). Piso: mais de 10.000 curtidas verificadas; carrinho laranja do TikTok Shop; animação 3D ou 2D.

## 2. Formato do vídeo 3D (Blender) — padrão único de produção (desde 29/12/2026)

Detalhes técnicos em `docs/FORMATO_3D_PADRAO.md`, `library/3d/README.md` e `docs/PRE_RENDER_CHECKLIST.md`:
- **3D em código no Blender** (4.5.x LTS, Cycles) montado com `library/3d/` (`tsf/library3d.py`). Render: `720x1280`, `6` amostras, `OIDN`, `--existing skip`.
- **Sem poluição visual:** proibidos overlays, cards ou etiquetas sobrepostos e imagens prontas jogadas na tela. Tipografia cinética de alto nível (seção 2.4) entra como edição limpa, nunca como template fixo nem como poluição. A foto ou o vídeo original real do produto composto na cena é a exceção obrigatória (ver 2.1).
- **Proibido gerar imagem ou vídeo com IA** (nada de GenerateImage/GenerateVideo/Veo/Sora/Midjourney/SD). Visual = componentes 3D paramétricos no Blender + **fotos/vídeos reais** do produto exato (múltiplas fontes, sem textos/selos de marketplace). A geometria procedural **nunca** representa o produto (ver 2.1).
- **Gancho em 2 s:** a abertura tem que prender nos 2 primeiros segundos direto na situação reconhecível da historinha. Não existe frase fixa, modelo obrigatório nem tipo de abertura obrigatório (pedido do Arthur em 18/12/2026: "PARA DE COLOCAR AS COISAS FIXAS").
- **Gancho: seguir o padrão do que já deu certo (desde 18/12/2026, pedido do Arthur)**: "quero que vc sempre busque fazer no padrão do que já deu certo". O vídeo que viralizou foi `corda-pular-3d-v1` (74.000 views): informativo, de curiosidade, sem cara de anúncio. **Quanto menos o vídeo parecer anúncio, melhor.** Antes de escrever o gancho, consulte `analytics/BASELINE.md` e `analytics/GANCHOS.md`. A abertura fixa `"Eu sei que você..."` continua **proibida** (revogada em 18/12/2026). Vale para 3D e 2D.
- **Personagens vivos (sub-componentes 100% animados):** combine peças de `library/3d/` (corpo, rosto, cabelo, barba, sobrancelhas, roupa, acessórios) para dar personalidade única a cada personagem. Todo sub-componente (olhos, piscada, boca/visemas, sobrancelhas, mãos, respiração) precisa ser animado. Continuam **permanentemente banidos** `character3d.py`, `character_v2`, stock rigados (`man-rigged.glb`, `human-muscles-rigged.glb`) e humanos de blocos (seção 2.2).
- **Estrutura de historinha (45–60 s alvo; aceito 25–90 s):** gancho imediato na dor cotidiana (0–2 s) → escalada identificável com personalidade e humor (com easter egg sutil de meme no cenário/roupa) → virada onde o **produto real** entra como solução (sempre via foto/vídeo original real, ver 2.1) + prova social real se houver fonte verificada → desfecho satisfatório → CTA falado + pergunta para comentar.
- **Skills e auditoria 3D:** use `.agents/skills/tiktok-3d-storyteller/`, `.agents/skills/blender-component-library/`, `.agents/skills/blender-3d-director/` e `.agents/skills/tiktok-3d-producer/`. Valide `contracts/story.json` (`tools/validate-story.py`), `library/3d/registry.json` (`tools/validate-3d-library.py`), `tools/audit-3d-scene.py` e frames `--test` (incluindo `s_cover:1`) antes do render completo.


### 2.0.1 Padrão de Atuação 3D, Produto Oficial em Imagens, Malícia TikTok-Safe, `/watch` e Economia de Tokens (desde 30/12/2026, 02:37 BRT, pedido do Arthur)
- **Produto no 3D SOMENTE por imagens oficiais originais (PROIBIDO vídeo de produto no 3D):** nunca coloque vídeos de terceiros ou de vendedores para mostrar o produto em vídeos 3D (um vídeo de terceiro pode mostrar um item ligeiramente diferente e gerar restrição no TikTok Shop). Use exclusivamente **imagens oficiais originais do anúncio do produto exato** (recortes limpos, cards fotográficos, tela de celular, zoom animado) — e continua **PROIBIDO** modelar o produto em 3D ou gerar imagem por IA.
- **Personagens atraentes, distintos e atuação de corpo inteiro (zero boneco parado / zero flutuação):**
  - Cada personagem deve ser visualmente atraente (proporções estilizadas tipo Pixar/Illumination, olhos expressivos com sclera/íris/pupila/brilho, sobrancelhas, pálpebras) e claramente distinto dos outros (silhueta, rosto, cabelo, paleta, roupa, personalidade).
  - **Etapa isolada e obrigatória de planejamento de atuação (`contracts/acting-map.json`, desde 30/12/2026, 10:17 BRT):** ANTES de codar ou animar qualquer cena no Blender, rode uma etapa dedicada em **contexto limpo e isolado** (subagente/processo separado que recebe **somente** o roteiro com tempos, os personagens e o staging), seguindo `templates/contracts/BRIEF_acting_map.md`. Para cada beat/fala e **CADA personagem em cena (quem fala E quem escuta)**, responda: o que sente e pretende (`emotion`, `intent`), para onde olha (`gaze`), o que fazem rosto, cabeça, torso, braços e mãos, quando começa/termina e **por quê**. Valide com `python3 tools/validate-acting-map.py work/<slug>/contracts/acting-map.json` (produção bloqueada sem ele). O código de animação **executa esse mapa** (`apply_acting_map_body` e `apply_acting_map_face`), nunca escolhendo gestos genéricos.
  - **Atuação natural, contida e com propósito (PROIBIDO movimento constante / convulsão, desde 30/12/2026, 10:16 BRT):** "tudo animado" significa vida natural, **NUNCA** agitação sem parar.
    - **Quem fala (`speaker`):** faz **1 ou 2 gestos claros** apenas nas batidas de ênfase (`emphasisBeats`), com *ease-in*, breve *hold* no ápice e *ease-out* suave voltando à pose relaxada de descanso (`restPose`). **Holds e pausas são permitidos e desejáveis.**
    - **Quem escuta (`listener`):** fica **calmo e vivo**, com braços em repouso (`rest_lap` / `rest_relaxed` / `rest_crossed`), reagindo com respiração sutil, piscadas naturais, contato visual e pequenos movimentos de rosto/cabeça **motivados pelo que o outro está falando** — nunca gesticulando ou tremendo enquanto o outro fala.
  - **Zero flutuação e zero pés afundados (grounding + espaçamento):** pés/quadril sempre apoiados no chão/assento (`ground_character_feet`, `zBase >= -0.025m`), personagens espaçados `>= 0.85m` para evitar mãos atravessando o corpo. Rode `blender --background --python tools/check-3d-acting-and-grounding.py -- --scenes-dir work/<slug>/blender/scenes --acting-map work/<slug>/contracts/acting-map.json --out work/<slug>/qa/acting-grounding.json` antes do render final.
- **Malícia leve / humor sugestivo TikTok-safe (reversão da proibição de 24/12/2026):** historinhas de casal e situações cotidianas podem e devem usar malícia leve, flerte, provocação bem-humorada e duplo sentido brincalhão — sempre **dentro dos limites do TikTok Shop**: personagens adultos vestidos (ex.: pijama), **zero nudez, zero ato ou termo sexual explícito**.
- **Passo final obrigatório `/watch` (revisão crítica assistindo o vídeo inteiro):** antes de entregar qualquer vídeo (`/3d` ou `/2d`), rode a skill vendored `skills/watch/scripts/watch_local.py` (baseada em `bradautomates/claude-video`, licença MIT), assista o vídeo completo (frames + transcrição alinhados na linha do tempo), inspecione criticamente história, grounding/flutuação, atuação de corpo inteiro, beleza dos personagens, fidelidade do produto e sincronia, e salve o veredito em `deliveries/<slug>/qa/watch-review.md` com `VEREDITO: APROVADO`. Se reprovar, corrija e re-renderize antes de entregar.
- **PROIBIDO ombros travados e caminho CloudRig/poses FK manuais APOSENTADO (regra permanente desde 30/12/2026, 14:21 BRT):**
  - O caminho antigo de poses FK codificadas na mão ou retargeting customizado sobre CloudRig (Snow/Rain — `RIG-Snow` / `RIG-rain`, `apply_acting_map_body`) está **APOSENTADO permanentemente** por gerar ombros travados/encolhidos e tronco rígido.
  - **Padrão obrigatório:** use personagens cujo esqueleto bate **nativamente** com biblioteca profissional de captura de movimento via **Blender NLA com crossfades suaves** — padrão atual: **Microsoft Rocketbox (MIT)** via `char_rocketbox_native_v1` (`library/3d/characters/rocketbox_native_v1.py`, 115 avatares distintos + 25 clipes nativos `talk`/`listen`/`idle`) + `anim_nla_native_acting_v1` + lip-sync por blendshapes de áudio via **Rhubarb Lip Sync** (`anim_rhubarb_viseme_v1`, 15 visemas Oculus + 52 expressões ARKit), sempre guiados pela etapa isolada de `contracts/acting-map.json`.
  - **Gate automático obrigatório:** `tools/check-3d-acting-and-grounding.py` bloqueia clavículas/ombros travados (`clavicleMotionRangeDeg < 2.5°`), tronco rígido (`spineMotionRangeDeg < 1.2°`), tremor/jitter e uso de rigs CloudRig aposentados.
  - **Prévia curta em movimento obrigatória antes do render completo:** antes de renderizar todos os planos na GPU, gere e inspecione uma prévia curta (~5–8 s, 24–30 fps) confirmando fluidez real de ombros, coluna, braços, rosto e lip-sync.
- **Animação profissional contida + limites articulares + lip-sync por visemas + olhar travado (atualizado 30/12/2026, 10:17 BRT):**
  - **Corpo e braços (`library/3d/animations/mocap_retarget_v1.py`):** execute `contracts/acting-map.json` com `apply_acting_map_body()` (poses de estúdio limpas com *ease-in/out*, limites articulares rígidos — pulsos travados em `±0.42 rad` — e zero *finger-wave* ou *sway* empilhado). Se usar mocap (`apply_mocap_sequence`), aplique suavização gaussiana de quatérnios, clipes calmos verificados e intensidade contida; PROIBIDO clipes agressivos de briga em loop ou em ouvintes.
  - **Boca, olhar e sobrancelhas (`library/3d/animations/facial_acting_v1.py`):** execute `apply_acting_map_face()` com visemas pt-BR visivelmente distintos (`OU` biquinho, `EE` aberto lateral, `FV` lábio inferior, `BMP` lábios fechados, menos abertura excessiva de queixo e RMS suavizado), `LIMIT_ROTATION` local obrigatório em `DEF-Eye.L/R` (`X: -18°/+16°`, `Z: ±22°`, impedindo olho virado mostrando só o branco) e alvo de olhar travado no cone frontal com micro-sacadas raras e calmas.
  - **Áudio sem cortes de palavra e zero risada ElevenLabs (`tools/clean-narration-audio.py`):** **PROIBIDO** usar risadas do ElevenLabs (tags `[laughs]`/`[chuckles]`, risos escritos `haha`/`kkk` ou entonação pedindo "rindo"/"risinho") — rode `python3 tools/clean-narration-audio.py --check-script work/<slug>/contracts/script.json`. **PROIBIDO** usar `ffmpeg silenceremove` bruto com `stop_silence=0.06`; limpe silêncios apenas com `tools/clean-narration-audio.py` (análise espectral + energia, padding 80/120 ms, preservação de pausas curtas 0.20–0.38 s, crossfade cosseno 25 ms e verificação obrigatória por transcrição Whisper).
  - **QA de atuação natural/contida em ossos deform + limites + frames renderizados:** `tools/check-3d-acting-and-grounding.py` mede ossos `DEF-*` avaliados, permite *holds*/repouso (removida a exigência antiga de mexer braços a cada 2 s) e impõe **tetos superiores** contra convulsão/jitter (`armEnergy/s <= 0.85`, `listenerArmEnergy/s <= 0.22`, `armJitter <= 0.04`, `eyeEnergy/s <= 0.45`, `maxWristAngle <= 65°`, `maxEyeAngle <= 32°`, `zBase >= -0.025m`).
- **Processo ágil e econômico em tokens:** reaproveite componentes de `library/3d/` e scripts base existentes em vez de reescrever boilerplate do zero; valide frames de teste leves (`360x640`, 16 samples) e rode `check-3d-acting-and-grounding.py` antes de subir GPU no RunPod.


### 2.0.2 Benchmark de Qualidade Visual e Acabamento 3D (`DhahZh3h7YT` — somente qualidade técnica, nunca copiar conteúdo)
Adotamos o nível de craft visual do reel de referência técnica (`https://www.instagram.com/reel/DhahZh3h7YT/`, 720×1280 @ 30fps — prova de que qualidade vem de craft, não de resolução):
1. **Visual dos bonequinhos (prioridade):** Massinha original, limpa, colorida, fosca e macia (`clay3d.clay`), como em `corda-pular-3d-v1` e no Kokeshi. Preserve os materiais do componente: não aplique texturas realistas, micro-relevo ou `cinematic_craft_v1` nos bonequinhos. Use `setup_bonequinho_scene()` de `clay_bonequinho_v1` (Cycles, cor `Standard`, luz de estúdio macia original e cenário colorido), variando as cores e os objetos do cenário. Outros cenários e objetos podem ter texturas discretas, sem mudar esse visual.
2. **Formas conectadas e rostos legíveis:** preserve as formas e proporções originais dos bonequinhos simples (corpo arredondado, braços finos e mãos redondas); sem braços desconectados, cabelo ou barba tampando olhos e rosto, ou peças atravessando outras. Cabelo sempre fora dos olhos, silhuetas distintas e expressões legíveis em close-up.
3. **Iluminação clara, colorida e macia:** nas cenas com bonequinhos, use `setup_bonequinho_scene()` de `clay_bonequinho_v1` (Cycles, cor `Standard`, luz de estúdio macia original e cenário colorido). DOF sutil é opcional nos closes; evite iluminação cinza e apagada.
4. **Enquadramento e variedade de planos:** alterne plano médio, close-up no rosto e planos de detalhe sem nunca cortar personagens pela metade nas bordas; cenários com detalhes reais (quadros com arte, nunca moldura vazia).
5. **Cenário limpo (proibido partículas sem contexto) e apresentação limpa do produto:** **PROIBIDO** colocar partículas/pontos brancos caindo ou flutuando em ambientes internos (quarto, sala, cozinha) sem justificativa narrativa real (nunca use `add_atmospheric_bokeh_motes` em cenas internas). Nunca cole retângulos planos de foto do produto por cima do corpo dos personagens — exiba fotos oficiais originais em planos dedicados ou cards integrados sem tampar rostos/corpos.
6. **Legendas punchy de alta legibilidade:** 1 a 4 palavras por batida, fonte bold branca com destaque e contorno preto grosso.

### 2.0.3 NOVO PADRÃO 3D: histórias SEM humanos atuando (desde 30/12/2026, 14:40 BRT, decisão do Arthur) — SUBSTITUÍDO às 15:21 BRT pela seção 2.0.4 (bonequinhos simples de massinha)
O Arthur decidiu: os vídeos 3D **continuam no Blender** (continua **PROIBIDO gerar imagem ou vídeo com IA**), mas as histórias **não têm mais personagens humanos atuando**. A prévia com Microsoft Rocketbox (commit `f4f788d`) foi reprovada por ficar dura e estranha (*uncanny*), assim como Snow/Rain e os humanos procedurais. **Esta seção substitui** tudo o que as seções 2.0.1, 2.2 e os comandos/skills diziam sobre humanos protagonistas, Rocketbox, NLA nativo, lip-sync humano por visemas/Rhubarb e mínimos de clavícula/coluna.

- **Elenco aposentado para produções novas:** `char_rocketbox_native_v1`, `anim_nla_native_acting_v1`, `anim_rhubarb_viseme_v1`, `char_studio_human_v1` (Snow/Rain), `char_stylized_human_v1/v2`, além dos já banidos (`character3d.py`, `character_v2.py`, `man-rigged.glb`, `human-muscles-rigged.glb`, Grab3D, humano de blocos). Os arquivos ficam no repo só como histórico. `tools/validate-story.py`, `tools/validate-acting-map.py` e `tools/check-3d-acting-and-grounding.py` **bloqueiam** humanos atuando em produção nova. Entregas já publicadas em `deliveries/` continuam válidas (a regra não retroage).
- **Formato novo (`story.json > castFormat` obrigatório):** historinhas originais identificáveis (*"caraca, isso acontece comigo"*) contadas por:
  - `stylized_animals`: animais estilizados com personalidade (ex.: o cachorro de `tapete-gelado-cachorro-3d-v1`, `char_quadruped_dog_v1`);
  - `expressive_objects`: objetos com olhos/expressão simples (travesseiro, ventilador velho, despertador...);
  - `mascots`: mascotes (bactéria, poeira, gota, nuvem de calor...);
  - `explainer_3d`: cenas explicativas (corte transversal da anatomia/fenômeno, mecanismos, causa e efeito) — **nunca** corte do produto;
  - `mixed_nonhuman`: mistura dos anteriores.
  Cada personagem declara `subjectKind` (`animal`, `object`, `mascot`, `explainer_element`, `narrator_voice`). Áudio: narração ou vozes dos personagens (ElevenLabs `eleven_v4`), com o mesmo humor TikTok-safe.
- **Movimento pensado para o que o Blender faz bem em código:** movimentos de câmera, movimento com cara de física (queda, quique, balanço, inércia), *squash and stretch*, rigs simples e simpáticos (poucos ossos/pivôs: corpo, cabeça, orelhas, rabo, olhos) e transformações. Prefira personagens cujo movimento **não dependa** de atuação humanoide complexa nem de lip-sync preciso: boca simples (abre/fecha suave acompanhando a fala, sem "ba ba ba"), expressão por olhos, sobrancelhas, orelhas, postura e corpo.
- **Etapa isolada de mapa de movimento (`contracts/acting-map.json`, `schemaVersion: "2.0"`):** continua obrigatória, em contexto limpo, antes de animar, adaptada a sujeitos não humanos (`subjects[]` + `beats[].motion`). Para cada beat e **cada sujeito em cena (inclusive quem não está falando)**, planeje `role`, `emotion`, `intent`, `attention`, `actions[]` (técnica, o que se move, início/fim, motivo) e `rest`. Quem conduz a fala tem 1–3 ações motivadas; quem escuta/reage tem no máximo 1 reação sutil; nada de movimento constante nem tremor. Valide com `python3 tools/validate-acting-map.py work/<slug>/contracts/acting-map.json` (o `1.0` humano é recusado fora de `deliveries/`).
- **QA de movimento sem ossos humanos:** `blender --background --python tools/check-3d-acting-and-grounding.py -- --scenes-dir work/<slug>/blender/scenes --acting-map work/<slug>/contracts/acting-map.json --out work/<slug>/qa/acting-grounding.json` não exige clavícula/coluna/mãos humanas no mapa 2.0; mede movimento de corpo, objetos e escala (squash/stretch), bloqueia sujeito parado, agitação/jitter, flutuação (exceto sujeitos marcados `tts_allow_airborne`, ex.: nuvem) e afundamento, confere se cada ação mapeada aparece na cena e reprova humanos atuando aposentados. Nomeie a raiz de cada sujeito com o nome dele ou prefixo `animal_`, `mascot_`, `obj_`, `explainer_` ou `subj_`.
- **Prévia curta em movimento obrigatória antes do render completo** (~5–8 s, 24–30 fps, baixa resolução): confira fluidez, squash/stretch, física, câmera e ausência de tremor antes de subir GPU.
- **Revisão final obrigatória com `/watch`** continua igual (assistir o vídeo inteiro, checklist em `docs/commands/watch.md`, `VEREDITO: APROVADO`).
- **Continuam valendo:** produto só em **imagens oficiais originais** (nunca vídeo de terceiro) e **PROIBIDO recriar ou modelar o produto em código**; benchmark de qualidade https://www.instagram.com/reel/DhahZh3h7YT/ (só qualidade técnica); **zero risadas do ElevenLabs** e limpeza de silêncio só com `tools/clean-narration-audio.py`; humor TikTok-safe; biblioteca reutilizável `library/3d/` (crie animais, mascotes, objetos expressivos e elementos explicativos com ≥ 2 variantes); processo ágil e econômico em tokens.

### 2.0.4 PADRÃO 3D ATUAL: bonequinhos simples de massinha (desde 30/12/2026, 15:21 BRT, decisão do Arthur)
O Arthur decidiu: `Usa os bonequinhos mesmo, que fica mais suave, mano. Deu mais certo; os dos bonequinhos sempre deram certo.` **Esta seção substitui a 2.0.3** (regra das 14:40 de `sem humanos atuando`) e qualquer trecho anterior que proíba o bonequinho simples de massinha. Os vídeos continuam **no Blender**, e continua **PROIBIDO gerar imagem ou vídeo com IA**.

- **Elenco padrão:** os **bonequinhos simples, lisos e arredondados de massinha** dos vídeos que mais deram certo: `corda-pular-3d-v1` (349,8 mil views), `ref-7705289827498904852-3d-v1` (Kokeshi, 91 mil), `kit-shakan-bodysplash-3d-v1` e `kit-dermachem-acido-salicilico-3d-v1`. Componente reutilizável: **`char_clay_bonequinho_v1`** (`library/3d/characters/clay_bonequinho_v1.py`), com variantes de cabelo, barba, roupa, pele e cores (`esportista_faixa_vermelha`, `moca_cabelo_longo`, `moca_coque`, `rapaz_barba_bone`, `senhor_gorro_barba`, `rapaz_cacheado`, `moca_dermachem` — esta última é o busto original do Dermachem) e movimentos suaves com easing em `anim_bonequinho_motions_v1` (`animate_idle`, `animate_blink`, `animate_head_turn`, `animate_nod`, `animate_wave`, `animate_arm_to`, `animate_hop`, `animate_pop_in`).
- **Visual dos bonequinhos (prioridade):** Massinha original, limpa, colorida, fosca e macia (`clay3d.clay`), como em `corda-pular-3d-v1` e no Kokeshi. Preserve os materiais do componente: não aplique texturas realistas, micro-relevo ou `cinematic_craft_v1` nos bonequinhos. Use `setup_bonequinho_scene()` de `clay_bonequinho_v1` (Cycles, cor `Standard`, luz de estúdio macia original e cenário colorido), variando as cores e os objetos do cenário. Outros cenários e objetos podem ter texturas discretas, sem mudar esse visual. O componente porta diretamente o código original de `corda-pular-3d-v1`, Kokeshi e Dermachem; não aproxime nem redesenhe esses bonequinhos. Ao acenar, abra o braço para fora do corpo. Confira cada variante de frente e em 3/4 antes do render.
- **Banimento liberado só para esse estilo:** o bonequinho simples de massinha volta a ser permitido **apenas** via `char_clay_bonequinho_v1`. Continuam **fora**: Snow/Rain (`char_studio_human_v1`), Rocketbox (`char_rocketbox_native_v1` e NLA/Rhubarb), `man-rigged.glb`, `human-muscles-rigged.glb`, Grab3D, humanos de blocos, `character_v2` e os humanos estilizados reprovados do lençol v1 (`char_stylized_human_v1/v2`). Animais, objetos/mascotes expressivos e cenas explicativas continuam permitidos como complemento (`castFormat: mixed_bonequinhos`) ou quando a história pedir.
- **Contrato:** `story.json` de produção nova declara `castFormat` (`clay_bonequinhos` por padrão) e cada bonequinho declara `subjectKind: "clay_bonequinho"` e usa `char_clay_bonequinho_v1`. `tools/validate-story.py` bloqueia os elencos que continuam fora. Entregas antigas em `deliveries/` continuam válidas.
- **O que fez esses vídeos funcionarem:** narração conduzindo (narrator-led), curiosidade/explicação ou situação identificável; planos curtos que misturam o bonequinho com **closes 3D explicativos** (corte transversal da anatomia/fenômeno, mecanismo, causa e efeito — nunca do produto); movimento simples, suave e com propósito (pular, acenar, virar a cabeça, respirar de leve). **Não** exija lip-sync, mocap nem realismo estilo Pixar para os bonequinhos; boca simples muda de expressão.
- **Mapa de atuação isolado, leve:** antes de animar, em contexto limpo, `contracts/acting-map.json` `schemaVersion: "2.0"` com `subjectKind: "clay_bonequinho"`: para cada plano e cada bonequinho, o que ele faz, com qual movimento suave, quando e por quê. Poucas ações com propósito, sem tremor.
- **Mantidos:** roteiro original (sem copiar a referência), gancho forte, linguagem natural com gírias, detalhes de meme, malícia opcional TikTok-safe, produto só em **imagens oficiais originais** (**PROIBIDO recriar ou modelar o produto em código**, nada de vídeo de terceiros), **prévia curta** antes do render completo, revisão final `/watch`, zero risada ElevenLabs, `tools/clean-narration-audio.py`, biblioteca reutilizável e economia de tokens.


### 2.0.5 REGRA PERMANENTE: 100% 3D no Blender (outros formatos aposentados) + Efeitos de Câmera Obrigatórios no Mapa (desde 01/01/2027, 16:00 BRT, decisão do Arthur)
- **Versão do padrão:** `2.0.5` (atualizada em 01/01/2027, 16:00 BRT).
- **Todos os vídeos são obrigatoriamente 3D no Blender:** o Arthur aposentou 2D, Aura Drop, Surpresa e qualquer outro formato. Esqueça outras opções — toda produção de vídeo TikTok Shop é **100% 3D no Blender** com os bonequinhos simples de massinha (`char_clay_bonequinho_v1`). (Os documentos/scripts antigos de 2D ficam apenas como arquivo histórico no repositório.)
- **Câmera NUNCA parada ou travada (regra permanente da pipeline):** todo plano/beat de todo vídeo 3D precisa ter efeito de câmera planejado **antes de animar**, no mapa isolado (`contracts/acting-map.json`), campo obrigatório `beats[].camera`:
  - `effect`: um de `slow_push_in` (aproximação suave), `zoom_punch` (zoom marcado na batida), `focus_rack` (foco em personagem específico que fala ou reage), `pan_truck` (travelling lateral), `orbit_subtle` (órbita discreta), `handheld_drift` (respiração orgânica contida), `whip_transition` (entrada ágil entre planos), `dolly_out_reveal` (abertura revelando produto/cena) ou `tilt_reveal`.
  - `target`: quem ou o que a câmera foca (ex.: `"Caio"`, `"Bia"`, `"casal"`, `"produto_oficial"`).
  - `tStart` / `tEnd`: intervalo em segundos dentro do beat (mínimo 0,30 s).
  - `purpose`: motivo narrativo claro do efeito.
  - `easing`: `ease_in_out`, `ease_out`, `ease_in`, `smoothstep`, `cubic_out`, `linear_gentle` ou `punch_out`.
  - **Qualidade contida e intencional:** efeitos elegantes e motivados, combinando com o movimento natural dos bonequinhos — **proibido** câmera estática/travada e **proibido** tremor constante enjoativo.
- **Validador e componente reutilizável:** `tools/validate-acting-map.py` reprova automaticamente qualquer mapa novo se faltar `camera` em algum beat ou se algum beat declarar câmera estática/travada. Use o componente reutilizável `anim_camera_moves_v1` (`library/3d/animations/camera_moves_v1.py`) para aplicar `beat["camera"]` direto no Blender.
- **Portão no `/watch`:** a revisão crítica final (`docs/commands/watch.md`, item 14) reprova imediatamente qualquer vídeo que tenha plano com câmera parada/travada.

### 2.0.6 Feedback do app (01/01/2027): manter os bonequinhos e retirar versões substituídas
Registros originais: `analytics/app-feedback.json`. O Arthur descartou `lencol-colchaz-casal-3d-v2` porque não gostou daquele padrão e pediu para manter o padrão atual, que está ficando bom.

- **Padrão rejeitado do Colchaz v2:** casal de humanos detalhados, feito com os rigs de estúdio **Snow e Rain** (`char_studio_human_v1`), rostos e cabelos esculpidos, pele e tecidos PBR, atuação facial/lip-sync complexo e quarto com iluminação baixa e tons apagados. O casal ficou praticamente o tempo todo sentado na cama, com gestos repetitivos; o produto ocupou um bloco dedicado longo. A v1 usava outro modelo humano também reprovado (`char_stylized_human_v1`).
- **PROIBIDO em vídeos novos:** repetir esse padrão ou recriar humanos detalhados semelhantes com outros nomes, inclusive usando esses vídeos antigos como base de cena. Humanos são **somente** os bonequinhos simples, lisos e arredondados de massinha `char_clay_bonequinho_v1`, com movimento suave e com propósito, em cenário colorido e claro (`setup_bonequinho_scene()`), como corda-pular, Kokeshi e Shakan (seção 2.0.4). Animais, objetos e cenas explicativas continuam permitidos conforme a seção 2.0.4.
- **Histórias continuam livres:** o Arthur rejeitou o padrão; **não** proibiu histórias de casal, cenas de quarto, produtos de cama nem humor malicioso TikTok-safe. Não refazer esse vídeo do Colchaz no padrão antigo.
- **Portão:** `tools/validate-story.py` e `tools/validate-delivery.py` bloqueiam o padrão rejeitado em produção nova. Copie `contracts/story.json` e `contracts/acting-map.json` para cada entrega 3D nova. Na prévia e no `/watch`, reprove se os frames mostrarem humanos detalhados fora do padrão, mesmo que os metadados digam outra coisa. Entregas históricas registradas em `config/deliveries_before_feedback_20270101.json` permanecem no histórico e não são reprocessadas.
- **Nova versão substitui a anterior na lista pronta:** o Arthur também descartou `camiseta-canelada-3d-v1` e `mascara-dormir-fone-bluetooth-3d-v1` porque as v2 já tinham saído. Ao refazer um vídeo, mantenha o mesmo nome-base, altere apenas o número final `-vN` e declare no `deliverable.json` novo `"replaces": ["nome-3d-v1"]` com todas as versões anteriores que ele substitui. Se o nome mudar, esse campo é obrigatório. Se for um vídeo independente com nome parecido, use `"replaces": []`.
- **Retirada automática pelo script:** depois de publicar a nova versão, é obrigatório rodar `python scripts/retire_superseded.py --slug <nova-versão> --apply --attempts 6 --delay 10` (sem `--apply`, só simula). Só retira depois de baixar do app o vídeo e a capa da nova versão e confirmar bytes e SHA-1. Sem declaração explícita, exige exatamente a mesma série, versão anterior, mesmo produto e mesma referência ou mesma história; nunca casa apenas por produto ou nome parecido. A substituição declarada também exige o mesmo produto.
- **Preservação:** a versão anterior `pronto` passa para `descartado` (fora da lista principal, acessível em Descartados). Arquivos, histórico, vídeos já `postado` e feedback existente ficam intactos. A retirada usa PATCH de status e **nunca** `/review`, para não criar feedback em nome do Arthur. Não altera entregas retidas. Se a conferência falhar, a versão anterior permanece e a entrega não deve ser anunciada como concluída até corrigir.
- **Rede de segurança:** o radar de 30 minutos pode rodar `python scripts/retire_superseded.py --new --apply` em um checkout atualizado da `main`, para retirar versões anteriores de entregas novas caso a etapa de entrega tenha sido esquecida. Essa execução não grava feedback.
- **Leitura do feedback:** o radar agendado lê somente `GET /api/feedback`, que contém as marcações e observações do Arthur. Descarte por substituição é apenas organização da lista, não uma crítica ao estilo. Analise os registros para melhorar a pipeline sem apagar as observações.

### 2.1 Produto real: PROIBIDO recriar ou modelar o produto em código (obrigatório desde 24/12/2026, 08:42 BRT, pedido do Arthur)
Vale para **2D e 3D**, para a capa e para qualquer IA (Grok Bot, Antigravity/Gemini, Claude, Cursor...).
- **PROIBIDO recriar ou modelar o produto em código**: nem em **2D** (SVG, HTML, CSS, Canvas, peças da `library/`, HyperFrames) nem em **3D** (Blender, malhas procedurais, props 3D). Isso inclui desenhar, esculpir ou montar uma "versão" do produto, mesmo parecida.
- **PROIBIDO inventar ou mostrar peças, partes ou mecanismos internos do produto que não existem no produto original.** Motivo real: o Arthur tomou uma **restrição no TikTok por representação enganosa** depois que um vídeo recriou um **irrigador bucal no Blender em 3D**, que não ficou igual ao original e mostrou partes internas que o produto original não tem.
- **Sempre que falar do produto ou mostrá-lo em tela** — em qualquer momento do vídeo, inclusive dentro de cenas 3D, no gancho, antes dos ~75% e na capa (`cover.jpg`) — **use APENAS as imagens/fotos ou os vídeos originais reais do produto** (recorte PNG de `assets/cutout/`, plano com a foto original ou tomada real do produto, sem textos/selos de marketplace). O recorte real pode flutuar, girar de leve, ganhar sombra, pedestal, arco luminoso e props de cenário ao redor, mas os pixels do produto são sempre da foto ou do vídeo original. Se precisar mostrar o produto antes dos ~75%, mostre a foto ou o vídeo original, nunca um modelo.
- **O que continua podendo ser modelado/ilustrado em 3D ou 2D:** os elementos de contexto e explicação que **não** são o produto em si — personagem, anatomia humana (dente, gengiva, coluna, pescoço, pele, fibra muscular, tecido), o problema (sujeira, bolinha no tecido, bactéria), metáforas visuais, cenários, gráficos, medidores e efeitos (água, fluxo, partículas).
- **Corte transversal / mecanismo:** aplica-se à **anatomia, ao efeito ou ao fenômeno** que o vídeo explica (ex.: dente e gengiva em corte, coluna e pescoço em corte, fibra do tecido virando bolinha), **nunca** ao produto. Nunca abra, corte ou "raio-x" o produto para mostrar o interior dele, e nunca invente peças internas.
- Na revisão de cada shot e da capa, confira: nenhum produto desenhado/modelado em código e nenhuma parte interna inventada do produto.

### 2.2 Personagens 3D: rigs de estúdio autorizados (desde 30/12/2026, 03:19 BRT) vs. ativos banidos — SUPERADO; vale a seção 2.0.4 (bonequinhos simples de massinha, 30/12/2026 15:21 BRT)
- **AUTORIZADO E PREFERIDO para humanos protagonistas (30/12/2026, pedido do Arthur):** personagens humanos profissionais feitos por estúdio, com rig corporal e controles faciais/expressões (ex.: **Blender Studio Snow v4 e Rain v3**, CC-BY 4.0, via `char_studio_human_v1` + `library/3d/characters/fetch_studio_rigs.py`, nunca commitando binários grandes no git e sempre preservando atribuição da licença). Customize cabelo, roupas, paleta e proporções em código para que personagens sejam claramente distintos.
- **RETIRADOS para humanos protagonistas:** `char_stylized_human_v1` e `char_stylized_human_v2` (humanos só de código procedural ficam com cara de boneco montado).
- **BANIMENTO PERMANENTE mantido apenas para os ativos rejeitados:** `character3d.py`, `character_v2.py`, `man-rigged.glb`, `human-muscles-rigged.glb`, modelos Grab3D antigos e humanos de blocos.
- **PROIBIDO usar o boneco procedural antigo construído em Python no Blender** (`lib/blender/character3d.py`, `person`/`character_v2`), que o Arthur já tinha reprovado como feio e mal construído.
- **PROIBIDO repetir o humano de blocos** (`add_stylized_diorama_human` / figura de caixas) que apareceu ao fundo em `s04` e `s12` de `tapete-gelado-cachorro-3d-v1`. Esse detalhe não entra no padrão.
- Vale para vídeos novos, cenas e capas, para qualquer IA. As entregas antigas que citam esses assets ficam como histórico. O guard (`tools/check-instruction-parity.py`, rodado pelos hooks e pelo CI) bloqueia arquivos novos ou alterados de produção que usem esses assets ou referências.

### 2.3 Garimpo gratuito de vídeos IA de referência (desde 25/12/2026; busca opcional no navegador desde 31/12/2026)
Fluxo oficial para achar vídeos de IA/animados do TikTok Shop Brasil, que servem para escolher o produto e entender a dor do público. A coleta básica não precisa abrir o app nem o navegador e não gasta tokens de IA. Desde 28/12/2026 o padrão `--prefer-format 3d` coloca referências 3D virais na frente.

```bash
python3 scripts/garimpo_videos_ia.py --out-dir /workspace/garimpo-ia --max-videos 20 --prefer-format 3d --min-likes 10000
```

1. Coleta por HTTP os vídeos em alta com produto no Brasil em `https://soldtrack.io/top/videos` (URL do vídeo, @criador, produto, preço, data, visualizações) e salva o ranking de produtos de `https://soldtrack.io/top` e `https://soldtrack.io/top/em-alta` em `soldtrack_rankings.json`.
2. Lê o radar editável `config/radar_perfis_ia.json` (perfis de criadores IA/explicadores que já serviram de referência) e puxa os últimos 30 vídeos de cada perfil (`--radar-limit 30`) com `yt-dlp --flat-playlist` (timeout por perfil; perfil com erro é ignorado sem travar).
3. Deduplica contra `deliveries/*/deliverable.json` e contra o histórico `--seen-file /workspace/garimpo-ia/seen.json`. O histórico só é gravado com `--mark-seen` ou depois, com `--mark-seen-only`, para permitir re-teste limpo.
4. Busca capa e metadados de cada candidato pelo oEmbed público do TikTok (em paralelo). Quando o oEmbed não traz `thumbnail_url`, a capa vem do JSON público da página do vídeo ou da miniatura do yt-dlp. Candidato sem capa é trocado pelo próximo.
5. Gera **uma única grade** `/workspace/garimpo-ia/grade.jpg` (5 colunas, selo `#NN` grande, barra com @criador, curtidas, views e produto), `/workspace/garimpo-ia/candidates.json` e `/workspace/garimpo-ia/referencias-do-dia.json`. A ordem prioriza candidatos com sinal de 3D e depois mais curtidas; `candidates.json` grava `preferFormat` e `formatHint`. Em `referencias-do-dia.json`, a lista `references` traz `rank`, `url`, `creator`, `product`, `likes`, `format` e `cover` (caminho relativo à pasta de saída). O agente olha a `grade.jpg` e, quando necessário, abre o vídeo, confirma quais `#NN` têm carrinho laranja e são animação 3D (ou 2D) e usa o link do vídeo + produto desses candidatos.

**Piso viral obrigatório (regra permanente atualizada em 31/12/2026, 13:43 BRT, pedido do Arthur):** é **proibido usar vídeo de referência flopado**. Toda referência do TikTok Shop usada pela descoberta ou pela produção (2D ou 3D, rotina agendada ou pedido manual) tem que ter o **carrinho laranja do TikTok Shop**, **mais de 10.000 curtidas verificadas** e ser **animação 3D ou 2D** como as nossas: bonequinhos de massinha, objetos com rosto, closes explicativos ou infográficos animados. **Descarte vídeos com pessoas reais filmadas.** Views são apenas informativas. O critério anterior, de 26/12/2026, baseado em visualizações foi **substituído**. Exatamente 10.000 curtidas não passa.

- O script descarta, **antes** de montar `grade.jpg`, `candidates.json`, `referencias-do-dia.json` ou gravar `seen.json`, todo candidato sem curtidas verificadas ou com curtidas que não sejam maiores que `--min-likes` (padrão 10000). As curtidas vêm do `like_count` do yt-dlp no radar, do `diggCount` do JSON público da página do vídeo, do oEmbed ou do SoldTrack quando essas fontes as informarem, e do yt-dlp individual como alternativa. Nunca estime curtidas pelas views. Se a página pública não devolver dados, o script não tenta contornar o bloqueio: usa outra fonte gratuita normal ou descarta o candidato.
- O radar coleta por padrão os últimos 30 vídeos de cada perfil (`--radar-limit 30`), e não só os 3–5 recém-postados. SoldTrack e radar entram juntos, com 3D primeiro e depois curtidas decrescentes. `candidates.json` e `referencias-do-dia.json` gravam `"minLikes"`, e o cabeçalho da `grade.jpg` mostra o piso (`> 10 mil curtidas`).
- O script descarta vídeos cuja página pública indique que não são do TikTok Shop e vídeos que se identifiquem como pessoas reais filmadas. A coleta HTTP não enxerga a tela: entradas `status: pendente_revisao_visual` estão aprovadas por curtidas, mas o agente **precisa confirmar visualmente** o carrinho laranja e a animação antes de produzir.
- Antes de escolher a referência, confira que `likes > 10000` e `likesVerified: true`; registre `trend.referenceLikes`, `trend.referenceLikesVerified`, `trend.referenceCart` e `trend.referenceFormat` no `research.json` (`trend.referenceViews` é opcional e informativo). No 3D, grave os mesmos dados em `product.referenceLikes`, `product.referenceLikesVerified`, `product.referenceCart` e `product.referenceFormat` de `contracts/story.json`. Para um link enviado manualmente pelo Arthur, confira as curtidas com `python3 scripts/garimpo_videos_ia.py --check-url <link>` ou pelos metadados de `factory analyze <link>`.
- Se **nenhum** candidato passar do piso, o script sai com código 2: **pare e avise**, a menos que a busca opcional no navegador encontre referências válidas. Nunca baixe o piso para preencher a grade.

**Busca opcional no TikTok web pelo navegador (garimpo diário):**
1. Rode primeiro o garimpo gratuito, que cria `<out-dir>/referencias-do-dia.json`. No navegador da box, abra `https://www.tiktok.com/search?q=<termo>` com buscas como `tiktok shop animação 3D`, `tiktok shop animação 2D`, `bonequinhos massinha produto` ou o nome de um produto. Também pode abrir os candidatos já encontrados.
2. Abra cada candidato e use **navegação normal**. Confira o carrinho laranja do TikTok Shop, as curtidas exibidas no vídeo e o formato, assistindo a um trecho para confirmar que é 3D ou 2D. Salve um print de cada vídeo em `<out-dir>/screenshots/<videoId>.png`.
3. Não use truques contra anti-bot: nada de simular erros de digitação, movimentos aleatórios, trocar identidade, resolver CAPTCHA ou contornar bloqueios. Se aparecer CAPTCHA, bloqueio de acesso ou tela que não permita ler o vídeo, pare a busca no navegador. Se já registrou observações válidas, junte-as; caso contrário, rode `python3 scripts/garimpo_merge_browser.py --out-dir /workspace/garimpo-ia --blocked`. Siga com o garimpo gratuito e confirme os candidatos pela grade e pelos dados gratuitos.
4. Registre **todos** os vídeos abertos, inclusive os descartados, em `<out-dir>/navegador.json`:

```json
{
  "observations": [
    {
      "url": "https://www.tiktok.com/@criador/video/7700000000000000000",
      "product": "Nome do produto",
      "likes": "12.5K",
      "orangeCart": true,
      "format": "3d",
      "views": "200K",
      "screenshot": "screenshots/7700000000000000000.png"
    }
  ]
}
```

Use `format`: `3d`, `2d`, `live_action` ou `unknown`. Em `likes`, copie o valor exibido no vídeo (`"12.5K"`, `"12,5 mil"`, `"1.2M"`) ou um número inteiro; se não conseguir ler, use `null`. Um valor arredondado como `"10K"` não prova que há mais de 10.000 curtidas. O print pode ser relativo à pasta de saída ou absoluto. `views` é opcional.
5. Junte os resultados: `python3 scripts/garimpo_merge_browser.py --out-dir /workspace/garimpo-ia`. O helper deduplica pelo ID do vídeo: uma observação válida prevalece sobre os dados automáticos, atualiza curtidas, carrinho e formato, anexa o print e marca `status: confirmado`; vídeos novos válidos são acrescentados se não tiverem sido entregues ou vistos. Uma observação inválida remove o mesmo vídeo da lista e vai para `rejected`. Referências não abertas no navegador continuam na lista como `pendente_revisao_visual`. A lista final ordena **3D primeiro**, depois 2D e então formato desconhecido. O helper não grava `seen.json`; para marcar o histórico depois, use o comando de garimpo com `--mark-seen-only`, que também inclui as referências acrescentadas pelo navegador. `candidates.json` e `grade.jpg` preservam a coleta original; depois da junção, a lista principal é `referencias-do-dia.json`.

Se o navegador não estiver disponível, confira a capa e o vídeo pelas fontes gratuitas; sem confirmação, descarte a referência.

Proposta e entrega: proponha uma historinha original inspirada no produto e na dor da referência. Os vídeos finalizados ficam no app e o **Arthur posta sozinho**; **nunca poste automaticamente**.

### 2.4 Padrão adaptável de edição de alto nível e skills adotadas (atualizado em 29/12/2026, pedido do Arthur)

O polimento da edição segue o nível de um corte profissional (After Effects CC / CapCut Pro), sustentado pelas skills de edição de vídeo avaliadas e adotadas do GitHub em `skills/video-editing/` (veja `skills/video-editing/README.md` e `skills/video-editing/pinned.json`):
- **`skills/video-editing/beat-synced-edit/`** (`ZiadAbdelkarim/beat-synced-edit`, MIT): análise real de batidas, energia e *flash montage* com `librosa` + FFmpeg.
- **`skills/video-editing/aeon-music-video/`** (`AEON-7/aeon-music-video`, MIT): compositor áudio-reativo com cadeias FFmpeg de *exposure flash*, *bloom*, aberração cromática e *hard cuts* sincronizados aos graves.
- **`skills/video-editing/ffmpeg-recipes/`** (`n0an/ffmpeg-skill`, MIT): receitas FFmpeg categorizadas para filtros CC, overlays, áudio e encoding.
- **Referências pinadas:** `kajisho5/ffmpeg-skill` (MIT), `heygen-com/hyperframes` (Apache-2.0, já em uso no pipeline) e `AskEditor/ai-video-editing-skills` (MIT).

Técnicas obrigatórias de ofício (sem poluição visual; **nunca** crave clipes fixos nem templates repetitivos):
- **Tipografia padrão TikTok (OBRIGATÓRIA em Aura Drop e padrão recomendado):** fonte oficial **TikTok Sans Bold** (`assets/fonts/TikTokSans/TikTokSans-Bold.ttf`, licença SIL OFL 1.1, estilo *Classic* do TikTok), **texto branco (`#FFFFFF`) com contorno preto (`#000000`)**, legível e limpo. **Proibido** em Aura Drop usar múltiplas legendas cinéticas com glow colorido/laranja ou caixas explicativas.
- **Color grading / filtro CC forte nos clipes:** alto contraste, pretos profundos, split tonal escuro/frio (teal/aço ou cinematográfico conforme a cena, referência visual `facas-laminas-caos-aura-v1`), nitidez calibrada e vinheta escura. Nunca deixe clipe "cru" ou lavado sem filtro.
- **Movimento e ritmo na batida:** *speed ramps* entrando no drop, *exposure flashes* curtos, *micro-zoom punch-in* e tremor direcional de câmera sincronizados à música. No **Aura Drop** são efeitos **somente visuais**: gere o mapa de batidas, ataques e drop com `tools/aura-drop-edit.py` (skill `beat-synced-edit` + `librosa`) e coloque **todo** corte, flash, tremor, zoom e speed ramp exatamente em uma batida (tolerância de ±1 frame).

Vale para 2D, 3D e edits. Continua proibido gerar imagem ou vídeo do produto com IA, modelar o produto em código e reutilizar o visual de um vídeo nosso anterior.

### 2.5 Formatos virais de edição de produto (atualizado em 29/12/2026, 10:02 BRT, pedido do Arthur)

Além do explicador que replica a referência, dois formatos de edição entram quando o pedido, a fila ou a referência pedirem. Os dois continuam exigindo referência viral com **carrinho laranja do TikTok Shop, mais de 10.000 curtidas verificadas e animação 3D ou 2D** e produto **somente** em foto ou vídeo original real.

- **Desfecho no drop farmando aura** (`editFormat: drop-aura` — **Padrão Aura Drop Phonk atualizado em 29/12/2026, 10:02 BRT**):
  - **Música obrigatória:** escolha um **phonk famoso que todo mundo conhece** na lista curada `config/aura_phonk_tracks.json` (ex.: *INTERWORLD - METAMORPHOSIS*, *Kordhell - MURDER IN MY MIND*, *DVRST - Close Eyes*, *Hensonn - Sahara*, *MoonDeity - NEON BLADE*, *LXNGVX - Montagem Mysterious Game*, *MVTRIIIX - SLAVA FUNK!*, *Eternxlkz - SLAY!*). Proibido usar música desconhecida/sem personalidade. Sempre grave `audioUrl` e `audioLabel` verificados no `deliverable.json` e no `card.json`.
  - **Clipe herói de AURA épica:** tem que ser uma cena **foda** que transmita aura real (referência aprovada pelo Arthur: Kratos em `facas-laminas-caos-aura-v1`), com **filtro/color grading forte** em todos os clipes.
  - **SOMENTE A MÚSICA:** o áudio é exclusivamente o phonk famoso escolhido em `config/aura_phonk_tracks.json`. **Proibido** adicionar qualquer efeito sonoro (*whoosh*, *impact*, *riser*, *hit*, *boom*, etc.), narração, voz, áudio original dos clipes ou outra camada sonora. Só é permitido normalizar o volume e aplicar fades de entrada/saída. Registre `audio.mode: "music-only"` e `voice.narration: false`; não crie `sfxPlan` nem `sfxProfile` com SFX.
  - **A música conduz toda a edição:** antes de montar, detecte as batidas, os ataques (*onsets*) e o **drop** com a skill `skills/video-editing/beat-synced-edit/` ou `librosa`, por meio de `tools/aura-drop-edit.py`. **Cada corte, flash, tremor, zoom e speed ramp começa exatamente em uma batida**; speed ramps também terminam em uma batida. O ritmo vem da faixa escolhida para aquele vídeo, não de intervalos fixos.
  - **ZERO explicação do produto:** **nunca** explique ficha técnica, material, funcionamento ou benefícios do produto no vídeo.
  - **UM único texto fixo no centro da tela:** curto (6–70 caracteres), adaptado **para cada produto** ao seu público e à situação de uso, para a pessoa se identificar com a frase e querer clicar no carrinho laranja. Exemplo aprovado pelo Arthur, para uma faca de presente para o pai: **"Se seu pai gosta de churrasco, você tem que fazer isso"**. Estilo **Classic do TikTok**: **TikTok Sans Bold**, **branco (#FFFFFF) com contorno preto (#000000)**, sem caixas coloridas nem texto trocando toda hora. Registre em `auraOverlay` no `deliverable.json`.
    - **Bons exemplos adaptados:**
      - Faca para presente de pai: "Se seu pai gosta de churrasco, você tem que fazer isso"
      - Capacete para motociclista: "Se você anda de moto todo dia, você tem que fazer isso"
      - Tapete gelado para cachorro: "Se seu cachorro derrete no calor, você tem que ver isso"
      - Produto de skincare para presentear a mãe: "Se sua mãe adora cuidar da pele, olha esse presente"
      - Suporte para celular no carro: "Se você passa o dia dirigindo, você precisa ver isso"
    - **Exemplos proibidos:** "NÃO CLICA NO CARRINHO LARANJA SE NÃO AGUENTA", "O QUE TEM NO CARRINHO LARANJA NÃO É PRA QUALQUER UM", "CLIQUE NO CARRINHO LARANJA" (desafios e chamadas genéricas que servem para qualquer produto); "Esta faca é feita de aço inoxidável" (explicação do produto). Escreva uma frase própria para o público de cada vídeo.
  - **Drop no produto real:** corte seco no drop/pico do phonk revelando tomadas reais do produto alternadas de múltiplas fontes, com efeitos visuais na batida via `tools/aura-drop-edit.py` e skills de `skills/video-editing/`.
  - **QA do Aura Drop:** mantenha dentro do próprio `deliverable.json` os campos `beatMap` e `auraTimeline` gerados pela ferramenta (a entrega não precisa de arquivos extras). Marque `prerenderChecks.musicOnlyBeatSync: true`. Os validadores reprovam SFX ou voz, ausência do mapa de batidas, cortes/efeitos a mais de ±1 frame de uma batida e textos genéricos proibidos. Rode `tools/audio-qa.py critique <vídeo> --deliverable <pasta>/deliverable.json --out <pasta>/qa/audio`, que compara o áudio final com a música original. As entregas anteriores a esta mudança não são reprocessadas.
- **Vídeos de surpresa** (`editFormat: surprise-reveal`): reação de choque (preço, revelação) e, em seguida, a revelação real do produto. A reação pode ser atuação original, animação de contexto ou clipe de reação cuja licença permita o uso; o produto em si nunca é recriado, modelado nem gerado por IA.

**Vários vídeos e fotos reais do produto na edição (regra permanente desde 28/12/2026, 10:22 BRT, pedido do Arthur):** **nunca use um único vídeo de outra pessoa para mostrar o produto.** Sempre reúna **vários vídeos/clipes reais e fotos reais** do produto de **fontes diferentes** (ex.: vídeos de criadores/análises/unboxings + fotos reais de anúncios e da loja oficial) e alterne esses clipes e fotos de forma dinâmica na edição, sincronizados à batida e ao ritmo.

No explicador que replica a referência, o produto real continua entrando entre 65–85%. Quando a referência sair dessa janela ou de 45–60 s, a entrega pode declarar `followReferenceTiming` para casar com a referência; em `drop-aura` (15–90 s) e `surprise-reveal` (25–90 s), o produto entra no drop ou na virada (28–88%), sempre em foto ou vídeo original real.

## 3. Voz
**Exceção Aura Drop (`drop-aura`):** não usa voz nem roteiro de narração; siga a seção 2.5.
- Sempre ElevenLabs modelo **eleven_v4** (o mais novo), seguindo as boas práticas do V4: audio tags (`[curious]`, `[excited]`, `[surprised]`, `[short pause]`), pontuação para ritmo, MAIÚSCULA rara para ênfase, **números por extenso em pt-BR**.
- **Will** `CstacWqMhJQlnfLPxRG4` é o narrador **padrão** quando a referência não pede outro narrador. Se a referência tiver outra voz (feminina, jovem, personagem), use a voz curada que casa com ela.
- Chave em `ELEVENLABS_API_KEY` (`.env`). Rejeitadas: Keren, Matheus, Diego, Paulo Radames, Lucas, Lendário.
- `eleven_v3` só se o V4 estiver fora do ar (`voice.allow_v3_fallback: true`), e fica registrado (`v4Unavailable`).

### Roteiro de narração (obrigatório desde 28/12/2026, antes de `factory voice`)
Todo vídeo novo **narrado** tem, **antes da geração de áudio**, um roteiro detalhado em `script.json` (Aura Drop não tem narração; segue a seção 2.5):
- falas bem divididas por cena (`narrationPlan.lines[]` com `sceneId`);
- elenco de **1, 2 ou 3** vozes distintas conforme a referência (`narrationPlan.voiceCount` e `cast[]`);
- quem fala cada linha, `voiceId`, emoção, entonação, pausas e ênfases (`voiceSegments[]` com `emotion`, `intonation`, `emphasis`, `pauseAfterMs`);
- copy natural e bem escrita em pt-BR (`narrationPlan.copyNotes`).
`factory script` e `factory voice` bloqueiam se isso faltar. `factory qa` e `validate-deliverable` também bloqueiam entrega nova sem esse plano.

### Elenco multi-voz (obrigatório desde 22/12/2026, pedido do Arthur)
Sempre que o roteiro tiver **mais de um personagem atuando e falando**, **não** faça tudo numa voz só nem use voz genérica. Use vozes pt-BR curadas de alta retenção/conversão. Will entra quando for o narrador adequado à referência. Vozes rejeitadas continuam proibidas. Catálogo: `tsf/voices.py` e `factory voices [--json]`.

| `role` | Nome na ElevenLabs Web | `voiceId` | Quando usar |
|---|---|---|---|
| `colega_zoeiro` | `Lax` | `tS45q0QcrDHqHoaWdCDR` | Amigo/colega tirando sarro, provocação, piada (ex.: menino que zoa o Beto) |
| `jovem_masculino` | `Davi Andrei` | `2CECaLAGTS5NRGxgbcxr` | Protagonista masculino em 1ª pessoa, dúvida real do dia a dia |
| `jovem_descontraido` | `Talis - Natural, Descontraído, Real` | `E9a8LlXPNWtyvvSoZzrb` | Segundo jovem masculino em conversa rápida e informal |
| `animacao_energetico` | `Luciano - Energetic & Dynamic (Gudi)` | `FOhTvAmqIK234DPck9zT` | Personagem 2D/3D empolgado, surpresa ou reação exagerada |
| `jovem_feminina` | `Raquel - For Conversational` | `GDzHdQOi6jjf8zaXhCYD` | Protagonista feminina, amiga, namorada, esposa ou colega reagindo |
| `feminina_vendas` | `Roberta (Gudi)` | `ohZOfA9iwlZ5nOsoY7LB` | Segunda voz feminina, amiga recomendando produto ou alívio/descoberta |
| `feminina_suave` | `Roberta Smooth` | `RGymW84CSmfVugnA5tvA` | Personagem feminina calma, conversa íntima ou comentário acolhedor |
| `feminina_vibrante` | `Amandoca` | `r2fkFV8WAqXq2AqBpgJT` | Mãe, tia ou amiga muito expressiva/engraçada |
| `especialista_masc` | `Daniel` | `czvzJwIVS2asEKnthV40` | Médico, dentista, treinador, pai ou especialista dando explicação curta |
| `senior_masc` | `Sergio - Deep, Resonant and Clear (Gudi)` | `rnJZLKxtlBZt77uIED10` | Personagem sênior sério, avô firme ou autoridade clássica |
| `humor_idoso` | `Sergio - Friendly and Encouraging (Gudi)` | `RGbeQtiShYRDVCrd9b9w` | Avô ou senhor em cena cômica/animada |
| `senior_fem` | `Lucinda - Earthy and Wise` | `fs3nd19KF2GO2hLTzkBm` | Avó ou senhora sábia dando conselho/reação |

- **Pipeline automatizada:** preencha `voiceSegments` em `contracts/script.json` (junto com `voiceText` idêntico ao texto falado concatenado). `factory voice <slug>` gera cada personagem na sua voz, iguala o volume ativo dos secundários ao RMS do Will, costura com pausa natural (`voice.cast_pause_ms: 120` ms na troca de personagem), alinha os timestamps por palavra com `speaker` + `voiceId` e registra `voice.cast` no `deliverable.json` (validado em `tools/validate-deliverable.mjs`).
- **Handoff manual (ElevenLabs Text-to-Speech Web):** ao passar texto para o Arthur gerar na web, **sempre** entregue separado por personagem/trecho com nome exato da voz na ElevenLabs Web, `voiceId`, modelo `Eleven v4`, idioma `Portuguese`, sliders padrão (`Speed 1.0`), `MP3 44.1 kHz (128kbps)` e ordem agrupada por voz para trocar de voz o mínimo possível. Gere pronto com `factory voice <slug> --guide`.

## 4. Efeitos sonoros (SFX v3, densidade)
**Exceção Aura Drop (`drop-aura`): ZERO efeitos sonoros.** Use somente a música e edite nas batidas dela, conforme a seção 2.5. Todo o restante desta seção continua obrigatório para 3D, 2D, `surprise-reveal` e os outros formatos.
Regras completas: `docs/SFX_STANDARD.md`.
- **Um som em CADA evento visual**: zoom in/out, crescer/encolher, surgir/sumir, pop-up, texto que aparece, transição/corte, impacto, rotação, slide, contador, golpes repetidos, partículas.
- No frame exato; **nenhum trecho > 3,5 s sem efeito**; a voz nunca é mascarada; mix final **-14 LUFS**.
- Fontes: `assets/sound-library/` primeiro; depois Openverse só **CC0/PDM/CC BY** (crédito registrado no manifest para BY; nunca NC, ND ou SA) via `tools/sfx-search.mjs`. Efeito sintetizado por código só em último caso. **Nada de efeito gerado por IA.**
- `tools/audio-qa.py` tem que PASSAR antes de entregar. Música entra no mix (`assets/music/lofi-bed-v1.mp3`, cerca de 23 dB sob a voz), salvo se a referência for claramente sem trilha e o blueprint registrar isso. No formato Aura Drop (`drop-aura`), só a música pode ser ouvida e ela conduz todos os cortes e efeitos visuais. No formato `surprise-reveal`, a faixa pode conduzir o corte, com SFX e flashes nos transientes. Se o som for reutilizado do TikTok, grave `audioUrl` na entrega.

## 5. Texto, legenda e botão
- **cartCta**: NOME DO PRODUTO EM CAIXA ALTA + " AQUI", até 30 caracteres. **Nunca "laranja"** nem cor/carrinho/botão.
- CTA falado: "toca em <produto> aqui embaixo".
- **Hashtags (obrigatório desde 15/12/2026)**: no máximo **5** por legenda — **exatamente uma `#tiktokshopbrasil`** e as demais tags grandes e ativas do nicho, com **50 mil posts ou mais** (**nunca abaixo de 15 mil**). **Nunca `#fyp`, `#viral`, `#foryou`** (nem `#fy`, `#parati`, `#pravoce`, `#foryoupage`).
- **Volume real antes de entregar (obrigatório)**: confira o volume real de **CADA** hashtag no TikTok pelo endpoint público `https://www.tiktok.com/api/challenge/detail/?challengeName=<tag>` (sem `#`), campo `stats.videoCount` (helper: `tools/check-hashtags.py`). Grave no `deliverable.json` (e no `contracts/script.json`) o número de posts de cada tag no campo `hashtagCounts` (ex.: `{"#tiktokshopbrasil": 1234567, "#dicasdecasa": 450000}`).
- Legenda curta (≤ ~100 caracteres sem as hashtags).
- **Capa dedicada (`cover.jpg`)**: composição própria, 1080x1920, alto contraste, área segura 9:16. Proibido frame cru do vídeo com texto jogado por cima e proibido texto cobrindo o rosto do personagem. Se a capa mostrar o produto, use só a foto original real dele (nunca produto recriado/modelado em código — ver 2.1). Guia: `docs/CAPA_PADRAO.md`.

## 6. O app (PWA) mostra SÓ
Desde 26/12/2026 (pedido do Arthur) o kit de postagem no celular tem **só quatro coisas**: vídeo (+ Salvar vídeo), capa (+ Salvar capa), legenda + hashtags e o **link do vídeo de referência do TikTok**. Ele abre esse vídeo para adicionar o produto exato pela cesta amarela, porque pesquisar pelo nome do produto traz itens diferentes. Nome inteiro do produto, texto do botão e `searchTerm` deixam de ser informação de postagem. `productName` e `cartCta` continuam no `deliverable.json` para produção, roteiro e QA. Tudo com cópia em um toque. Sem dados falsos, nada técnico. O `factory deliver` gera isso em `work/<slug>/app/card.json`, com `referenceUrl` obrigatório (URL real de vídeo do TikTok: `vt.tiktok.com`, `vm.tiktok.com` ou `tiktok.com/@…/video/…`). Link de YouTube, página de produto ou URL inventada reprova. Entregas novas **não** exigem `searchTerm` e **não** usam Creator Search Insights. `card.json` antigo que ainda tenha `searchTerm`, `productName` ou `cartCta` continua válido (retrocompatibilidade).

Desde 28/12/2026 a entrega aceita, **em caráter opcional**, o link do áudio reutilizado no TikTok: `audioUrl` e, se houver, `audioLabel`. Os campos entram no `deliverable.json`, no `card.json` e no `deliveries/index.json` quando existirem. `audioUrl` precisa ser um link real do TikTok (página `/music/…`, atalho `vt`/`vm`/`t`, ou o vídeo de onde o som sai). Entrega que não usa som reutilizado do TikTok omite os dois campos e continua válida. YouTube, Spotify, página de produto ou URL inventada reprova. Não mexa no código do app neste repo: o índice só passa o campo adiante.

O app é PWA pessoal do iPhone, nunca App Store; o deploy é sempre na mesma URL da Vercel (fora deste repo). Toda pasta nova em `deliveries/<slug>/` na `main` entra no app único `https://tiktok-shop-app-eta.vercel.app`.

## 7. Estratégia
- **Copiar o que converte**: cada vídeo replica a construção de um viral de produto (`factory analyze` + `factory blueprint`). Não recicle o visual de um vídeo nosso anterior.
- **Vídeos originais (desde 19/12/2026, pedido do Arthur):** o agente pode e deve criar vídeo por iniciativa própria, sempre com a maior qualidade possível. Desde 28/12/2026 o padrão é **3D** (seção 2.0). Render 3D padrão: **RunPod**. Valem todos os padrões: eleven_v4, roteiro de narração, SFX v3, música, capa dedicada, QA (`factory qa` exit 0) e publicação automática no app. Comando padrão: `python factory.py 3d --original --slug <slug>`. A entrega **ainda exige** `referenceUrl`: um vídeo real do TikTok em que o produto exato aparece na cesta amarela. Sem esse link, não entrega. O research parte do produto real no TikTok Shop BR (nome exato, fotos reais, vendas só com fonte).
- **Vários vídeos do mesmo produto são permitidos e desejáveis**, sempre melhorando (slug `-v2`, `-v3`...). Priorizar tendências com muita gente produzindo e testar variações do produto em alta.
- Perfil "Faro de Produtos": nada com cachorro, nada genérico.
- Quando o Arthur dá exemplos, ele quer o princípio geral, não só aqueles casos.

## 8. Como trabalhar neste repo
- Um comando por estágio (`factory <estágio> <slug>`) ou o fluxo inteiro (`factory run <link>`). Estágios que pedem julgamento criativo (**blueprint**, **research**, **script**, **blender**) param com exit code 3 e um contrato a preencher em `work/<slug>/contracts/`. **Não finja automação**: preencha o contrato de verdade, valide com o próprio estágio e siga.
- Fila compartilhada entre orquestradores: `factory queue add|list|claim|done|fail|release` (trava atômica). Veja `docs/GEMINI_ANTIGRAVITY.md`.
- Configuração única: `factory.config.yaml` (+ `.env`). Nunca escreva caminho absoluto de máquina no código (o projeto roda em macOS, Windows e Linux).
- Script de cenas: gerado de `templates/blender-3d-explainer/scenes_template.py`; o visual segue o blueprint da referência. Caminhos sempre relativos a `ROOT`; registre todo movimento com `EV`/`EVF` (vira SFX).
- Ferramentas: `tools/validate-deliverable.mjs` (tem que PASSAR), `tools/validate-delivery.py`, `tools/validate-cover.py`, `tools/check-hashtags.py`, `tools/audio-qa.py`, `tools/sfx-place.py`, `tools/motion-scan.py`, `tools/sfx-search.mjs`, `tools/check-instruction-parity.py`, `tools/visual-reference-qa.py`, `tools/video-qa.py`. Render: RunPod GPU econômica (`runpod/`, RTX 3070 e outras baratas desde 23/12/2026; RunPod padrão desde 18/12/2026) (pod sempre apagado; teto de custo); Blender local-cpu só como fallback.
- **RunPod depois de clonar (qualquer IA):** copie `.env.example` para `.env`, preencha `RUNPOD_API_KEY` (variável de ambiente, nunca no git nem hardcoded), rode `python scripts/setup.py --all` e `./factory doctor`. O render 3D padrão é `factory render <slug>` ou `factory render <slug> --backend runpod`. Sem a chave, o fallback é `local-cpu`. Passo a passo: `docs/RUNPOD.md` e `runpod/README.md`.
- **Render 3D (ordem obrigatória desde 18/12/2026; substitui a ordem de 16/12/2026), sempre com as configurações fixas do render aprovado: `720x1280`, `6 amostras`, `OIDN`, `--existing skip`** — **proibido reduzir resolução (ex.: `540x960`) ou amostras abaixo do padrão**.
  1. **1ª opção (padrão): RunPod GPU** — desde 18/12/2026 01:33 BRT, a pedido do Arthur, o RunPod é o padrão permanente dos renders 3D do Grok Bot. `factory render <slug>` usa o RunPod sem flag (`render.backend: runpod`; `auto` = runpod quando há `RUNPOD_API_KEY`). GPU: desde 23/12/2026 05:25 BRT, a pedido do Arthur ("use uma máquina bem barata mas que já seja melhor que rodar localmente"), a GPU padrão é a fila **econômica** do RunPod: RTX 3070 (~US$ 0,13/h) → RTX A5000 (~US$ 0,16/h) → RTX A4000 (~US$ 0,17/h community / US$ 0,25/h secure) → RTX 3080 / 3080 Ti / A4500 / 4070 Ti / 4000 Ada. Todas são bem mais rápidas que o local-cpu e custam centavos por vídeo. A escolha tenta primeiro a **Community Cloud** (mais barata por hora), da GPU econômica de menor preço real para a maior, e só depois a Secure Cloud, também pelo menor preço. Se nenhuma da fila econômica tiver vaga, o fallback automático usa só **RTX 3090 / 3090 Ti**; GPUs caras (RTX 4090, 4080, 5080, 5090, A6000, A40, L40...) nunca entram automaticamente, para não estourar o saldo. Espera por vaga por até 15 min. O pod se desliga sozinho no fim, em erro ou no teto (`max_usd 2`, `max_hours 3`). O saldo é limitado: confira o custo em `runpod/runs/<slug>-<data>/summary.json`.
  2. **2ª opção (fallback): Blender local-cpu no box do Grok Bot** (8 vCPU, sem GPU; `render.processes: 2` × `render.threads: 4`) — usado só quando a `RUNPOD_API_KEY` está ausente ou o RunPod falha (`render.runpod.fallback_local: true`; o local pula os frames já prontos). Também com `factory render <slug> --backend local-cpu`. Frames de teste (`--test`) continuam sempre locais.
  - Para completar um render local parado, pare antes o processo local (um só escritor em `frames/`) e rode com `--existing skip`. Detalhes: `runpod/README.md`.
- Antes de cada vídeo: ler `docs/PRE_RENDER_CHECKLIST.md`, `analytics/LEARNINGS.md`, `analytics/BASELINE.md` e `analytics/GANCHOS.md`. O brief de research, roteiro e cenas recebe sozinho a seção "O que a retenção mostrou". Roteiro com `createdAt` a partir de 17/12/2026 reprova se as notas não disserem como o vídeo corrige os momentos fracos recorrentes (gancho em primeiro lugar). Entrega anterior a essa data não quebra.
- Mudou uma regra? O papel `regras` edita este arquivo num worktree, roda `python scripts/sync_agent_docs.py` e o orquestrador dá push na `main`. Sem isso o Antigravity continua na regra velha.

## 9. Retenção (obrigatório em toda produção, local ou na nuvem)

Isto é padrão do factory, não um extra. Um clone novo do `main` já traz o workflow, as ferramentas, o baseline e as entregas. Research, roteiro e cenas **leem** `analytics/LEARNINGS.md` antes de produzir. O job não posta no TikTok e não muda QA, app nem fila, fora o que está escrito aqui.

- **Onde fica:** `analytics/BASELINE.md` (catálogo), `analytics/LEARNINGS.md` (regras do próximo vídeo), `analytics/<slug>/insights.md` (seção "O que a retenção mostrou"), `analytics/<slug>/post.json` (tiktokPostId, shareUrl, publishedAt, matchConfidence), `analytics/<slug>/snapshot-48h.json` e, no 7º dia, `snapshot-7d.json`. Entrega ainda sem post entra em `analytics/catalog.json` como pendente e é tentada de novo todo dia.
- **Agenda:** GitHub Actions `.github/workflows/insights-daily.yml`, todo dia **09:00 America/Sao_Paulo** (cron `0 12 * * *`, 12:00 UTC) e `workflow_dispatch`. Sem os secrets, o job sai 0 e grava `analytics/STATUS.md` com "aguardando credenciais/aprovação da API". Não apaga curva já importada.
- **Backfill:** a primeira rodada e qualquer entrega sem `post.json` percorrem `deliveries/`, `examples/` e `GET https://tiktok-shop-app-eta.vercel.app/api/deliverables`. Casam pela legenda (texto sem hashtag; prefixo longo conta). Override manual: `analytics/<slug>/override.json` ou `deliveries/<slug>/post-override.json` com `{"tiktokPostId":"..."}`. Vídeo com 7 dias ou mais grava a curva atual como `snapshot-7d` e marca o de 48 h como indisponível se a janela já passou. Vídeo mais novo grava `snapshot-48h` (se a leitura foi antes de 48 h, o arquivo diz `early: true`).
- **Timeline:** `factory blender` grava `scene-plan.json`. `factory deliver` copia `timeline.json` e `scene-plan.json` para `deliveries/<slug>/`. Sem timeline, o relatório ainda marca gancho (0–2 s), personagem (3–6 s) e CTA.

Comandos (bash e PowerShell). Segredos nunca em texto puro no comando e nunca no git.

```bash
read -rs TIKTOK_CLIENT_KEY; export TIKTOK_CLIENT_KEY; echo
read -rs TIKTOK_CLIENT_SECRET; export TIKTOK_CLIENT_SECRET; echo
read -rs TIKTOK_REFRESH_TOKEN; export TIKTOK_REFRESH_TOKEN; echo
read -rs TIKTOK_BUSINESS_ID; export TIKTOK_BUSINESS_ID; echo
export TIKTOK_REDIRECT_URI="https://exemplo.com/auth/callback/"
python factory.py insights auth
python factory.py insights auth --code CODIGO
python factory.py insights backfill
python factory.py insights daily
python factory.py insights import curva.json --as-of 2026-12-16T15:05:00-03:00
```

```powershell
function Set-TsfSecret([string]$Name) {
  $sec = Read-Host $Name -AsSecureString
  $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
  try { Set-Item -Path "Env:$Name" -Value ([Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)) }
  finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
}
Set-TsfSecret TIKTOK_CLIENT_KEY
Set-TsfSecret TIKTOK_CLIENT_SECRET
Set-TsfSecret TIKTOK_REFRESH_TOKEN
Set-TsfSecret TIKTOK_BUSINESS_ID
$env:TIKTOK_REDIRECT_URI = "https://exemplo.com/auth/callback/"
python factory.py insights auth
python factory.py insights backfill
python factory.py insights daily
```

Secrets do GitHub (Settings → Secrets and variables → Actions), com estes nomes: `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET`, `TIKTOK_REFRESH_TOKEN`, `TIKTOK_BUSINESS_ID`. O redirect fica só na máquina de quem autoriza (`TIKTOK_REDIRECT_URI`).

Setup único do Arthur: app em https://business-api.tiktok.com/ com o formulário Accounts API Access (obrigatório desde 20/03/2026); escopos `video.list`, `video.insights` e `user.info.basic`; redirect https terminando em `/`; `factory insights auth` na conta @farodeprodutos; o `--code` imprime refresh token e open_id (`TIKTOK_BUSINESS_ID`). Enquanto a API não aprova, a curva do Studio entra pelo importador e gera o mesmo baseline.

Formatos do importador (`factory insights import <arquivo>`):

- Lote do Studio: `{"posts":[{"slugGuess","postId","postUrl","postDate","caption","views","avgWatchTime","fullWatchPct","durationS","curve":[[segundo,percentual],...]}],"notFound":["slug-ainda-nao-postado"]}`. `postDate` sem fuso é America/Sao_Paulo. Percentual 0–100 ou 0–1. A curva é de pontos de mudança; o relatório interpola.
- Lote genérico: `{"curves":[{"slug":"...","shareUrl":"...","video_view_retention":[{"second":0,"percentage":1}]}]}` ou um mapa `{"slug-ou-url":{"curve":[[0,100],[1,70]]}}`.
- CSV com cabeçalho: `slug,second,percentage` (opcionais: `share_url`, `published_at`, `views`, `avg_watch`, `full_watch_pct`, `post_id`). Sem coluna `slug`, use `--slug`.
- `--as auto` (padrão) grava `snapshot-48h` se o post tem menos de 7 dias e `snapshot-7d` se já passou. `--as 48h` ou `--as 7d` força o arquivo. `--app-json` usa uma lista local em vez de chamar o app.

## Fila remota (API do app)

A fila compartilhada pode ser a do app (https://tiktok-shop-app-eta.vercel.app, painel em `/painel`), guardada no Upstash Redis.
Os comandos são os mesmos: `factory queue add|list|claim|done|fail`, mais `factory queue heartbeat <id>` e `factory queue agents`.

- **Quando usa a remota:** se `FACTORY_QUEUE_TOKEN` estiver definido (no ambiente ou no `.env`, que fica fora do git).
  `FACTORY_QUEUE_URL` é opcional; o padrão é `https://tiktok-shop-app-eta.vercel.app`.
- **Sem o token:** usa a fila local em arquivo (`queue/queue.json`), como antes.
- `factory queue backend` mostra `remote` ou `local`.
- A API só conhece dois agentes: `grok` e `antigravity`. O CLI deduz pelo `--worker`/`TSF_WORKER`
  (se tiver "antigravity" ou "gemini" vira `antigravity`; senão `grok`). `FACTORY_QUEUE_AGENT=grok|antigravity` força.
- Os itens remotos saem no formato da fila local: `link` (= `url`) e `status` `pending|in_progress|done|failed`
  (`pronto`/`entregue` = done, `falhou` = failed, com `claimedBy` = in_progress). Os campos originais ficam em `remoteStatus` e `stage`.
- `done` marca `stage=entregue` e `status=pronto`; `fail` marca `status=falhou`.
- Enquanto trabalha num item, mande `factory queue heartbeat <id>` a cada poucos segundos (até ~30 s).
  Uma reserva sem batida há mais de 30 minutos volta a poder ser assumida.
- Limitações da remota: não há `release` nem `claim --id` (a API não oferece); a API não apaga itens.
- `factory run --next` também usa a fila remota quando o token está definido.
- O token vai só no cabeçalho `Authorization: Bearer ...`. Nunca imprima, registre ou versione o token.

## 10. Modo 2D (somente quando pedido, ou quando a referência for 2D)

Desde 28/12/2026 o 2D **não** é o padrão da produção nem da rotina agendada. Use `/2d` só quando o Arthur pedir 2D, ou quando o blueprint marcar `formatObserved: 2d`. **Regras do 2D: `docs/FORMATO_2D_PADRAO.md`**.

- **Como rodar:** comando universal `/2d` (`python factory.py 2d <link>` ou `python factory.py run <link> --format 2d`; ou `factory scenes2d <slug>` e `factory render2d <slug>`). Sem esse pedido, `factory run` e `/3d` são 3D. Textos: `docs/commands/2d.md` e `docs/commands/3d.md`.
- **Visual 2D:** replica a referência. Ativos criados e animados de contexto (personagem, anatomia, cenário, gráficos). **O produto nunca é desenhado em código**: aparece só pela foto original real (ver 2.1).
- **Proibido o molde fixo `2d-v2-infografico`:** não monte vídeo novo com a família `split-vs` / `hero-scene` / `xray-mechanism` / `gauge-meter` / `compare-items` / `product-scale` / `cta-pedestal` / `day-timeline` só porque ela existe. Essas peças ficam no acervo; entram só se coincidirem com a referência. O caminho padrão do 2D novo é cena `custom` com HTML próprio em `work/<slug>/scenes/<shot>.html`.
- **Sem buraco entre cenas:** revise os cortes quadro a quadro.
- **Números só reais e com fonte.**
- **Peças validadas:** se usar peça de `library/pieces/`, ela precisa estar validada (`python tools/validate-pieces.py`). Cena `custom` declara eventos de SFX no contrato.
- **Mapa de Elementos obrigatório (desde 29/12/2026, pedido do Arthur):** ANTES de produzir/renderizar qualquer vídeo 2D, crie `contracts/element-map.json` (schema em `templates/contracts/element-map.schema.json`) listando 100% dos elementos em tela (personagens, ícones, fotos do produto, textos, badges, fundos, gráficos e props), com animação de entrada, movimento contínuo/idle, ênfase, saída, tempos e cues de SFX. A pipeline (`tsf/twod.py`) recusa renderizar sem esse mapa validado por `tools/validate-element-map.py`.
- **Personagem = união de componentes (obrigatório desde 29/12/2026, 22:36 BRT):** TODO personagem (humano, mascote ou bactéria) precisa mapear em `components[]` e animar individualmente cada sub-parte: olhos/pupilas/pálpebras (piscar e olhar), boca (expressões e/ou lip-sync), sobrancelhas, corpo (squash & stretch) e membros/espinhos.
- **Proibido formas geométricas brutas como placeholder:** nunca use quadrado/retângulo branco descendo como raspagem ou blocos chapados onde cabe um elemento ilustrado/texturizado profissional (ver `docs/EFEITOS_2D_PROFISSIONAIS.md`). Todo elemento declara `visualQuality` no mapa e `tools/validate-element-map.py` bloqueia `<clipPath><rect>` orgânico.
- **100% dos elementos animados com propósito (ZERO estáticos e ZERO tremor constante):** nada fica morto em tela no 2D, mas os movimentos devem ser suaves, limpos e motivados (entrada + idle sutil com *easing* — nunca ficar tremendo/agitando sem parar). Personagem pequeno que fala precisa estar totalmente animado: lip-sync com as falas, piscada, movimento de cabeça e corpo, gestos e idle contínuo.
- **SFX em toda animação:** toda entrada, movimento ou animação de elemento precisa ter um SFX correspondente alinhado no mix (tolerância `<= 0,15 s`, audível com música e narração ~ -14 LUFS), exceto no Aura Drop (`drop-aura`), que é somente música.
- **Render 2D:** HyperFrames na nuvem de quem produz. Saída `build-tmp/video_noaudio.mp4`, depois `sfx`, `mix`, `qa` e `deliver`.
- **Todas as outras regras valem igual:** blueprint da referência, roteiro de narração, produto em foto original, eleven_v4, SFX v3, música, capa dedicada, hashtags, entrega. **Aura Drop em 2D segue a seção 2.5: somente música, sem narração e sem SFX.** O `deliverable.json` sai com `format: "2d-hyperframes"` e `checks.followsReferenceConstruction`.

## 12. Critérios Obrigatórios de QA Visual e Técnico (Zero Bugs) (desde 26/12/2026, pedido do Arthur)

Em 26/12/2026 o Arthur reclamou: "esse nosso QA está sem critérios de qualidade! os videos vem com bugs de mais!". Desde então, **nenhum vídeo pode ir para commit, push ou app sem passar nos dois portões abaixo**. Vale para 2D e 3D.

### 12.1 Portão automático bloqueante: `tools/video-qa.py`
Rode antes de qualquer push e só siga com **0 falhas** (exit 0) nos três arquivos:

```bash
python3 tools/video-qa.py work/<slug>/video.mp4 --cover work/<slug>/app/cover.jpg --out qa/video/<slug>-master.json
python3 tools/video-qa.py work/<slug>/app/video-web.mp4 --max-mb 8 --cover work/<slug>/app/cover.jpg --out qa/video/<slug>-web.json
# ou, direto na pasta: python3 tools/video-qa.py deliveries/<slug>
```

O portão reprova (exit 1) e mostra o timestamp exato de cada falha, gravando `report.json`:
- **Stream/container:** resolução exatamente `1080x1920`; FPS constante `30` (reprova VFR ou FPS diferente de 30); duração entre `25` e `90 s`; dessincronia áudio/vídeo até `0,35 s` (e áudio presente); `video-web.mp4` até `8 MB`; zero erros de decodificação do ffmpeg (vídeo e áudio).
- **Frames pretos/vazios/chapados:** análise a 2 fps em `180x320`; reprova frame preto/quase preto (média < 12 e desvio < 10) ou tela chapada/vazia (desvio < 8) por mais de `0,5 s` seguidos.
- **Congelado/sem animação:** diferença média absoluta entre frames consecutivos < 0,8 por mais de `2,5 s` seguidos (animação quebrada, render travado ou cena estática).
- **Capa dedicada (`--cover`):** `1080x1920`, até `300 KB`, não corrompida, não escura/vazia (média >= 18 e desvio >= 15).

Qualquer falha = corrigir e rodar de novo. **Proibido** entregar, fazer push ou publicar com falha no `video-qa.py`.

### 12.2 Revisão visual shot a shot (reprovação imediata)
O portão automático não enxerga erro de composição. Antes do push, gere e **olhe** `sheet_01.jpg` (1 quadro por shot), `cuts_sheet.jpg` (quadros logo antes/depois de cada corte), `cover.jpg` e quadros intermediários de cada shot. **Reprova na hora** se aparecer em qualquer quadro:
- clipping ou geometria atravessando objetos, chão, corpo ou produto;
- partes flutuando, soltas ou desconectadas (membros, props, sombras, setas);
- anatomia ou personagem torto, deformado ou com aparência artificial;
- texto cortado, ilegível, sobreposto a outro elemento ou invadindo o HUD do TikTok (topo, base e lateral direita);
- cena congelada ou sem animação;
- fundo vazio ou chapado;
- iluminação escura demais ou estourada;
- produto modelado/recriado em código ou partes internas inventadas (seção 2.1): o produto só aparece em foto original real.
- visual copiado de um vídeo nosso anterior (mesmo personagem, cenário, paleta ou família 2D fixa) ou construção diferente da referência.

### 12.3 QA contra a referência e contra entregas anteriores
`python tools/visual-reference-qa.py work/<slug>` (também chamado por `factory qa` e por `validate-delivery.py` em entrega nova) compara capa e folhas com `deliveries/*/cover.jpg` e bloqueia cópia visual de vídeo anterior. Entrega com `createdAt` ≥ 2026-12-28 sem `referenceReplication` / blueprint pronto reprova. Entregas antigas continuam válidas.

Registre o resultado da revisão (o que foi olhado e corrigido) junto do relatório do `video-qa.py`. Os testes do portão ficam em `tests/test_video_qa.py` e `tests/test_reference_replication.py`.

## 11. Clone autossuficiente (qualquer IA)

Quem clona `github.com/arthurgcorreia/tiktok-shop-factory` na `main` encontra o mesmo padrão, os mesmos comandos e os mesmos guards:

```bash
git clone https://github.com/arthurgcorreia/tiktok-shop-factory.git
cd tiktok-shop-factory
git config core.hooksPath .githooks
python scripts/setup.py --all
cp .env.example .env    # ELEVENLABS_API_KEY e RUNPOD_API_KEY; nunca commitar
./factory doctor
```

- Regras: `AGENTS.md`, o único arquivo padrão de regras (qualquer IA lê este arquivo).
- Comandos/skills portáteis `/2d` e `/3d` (fonte única `docs/commands/{2d,3d}.md`, sincronizados por `scripts/sync_agent_docs.py`): `.claude/commands/{2d,3d}.md`, `.claude/skills/{2d,3d}/SKILL.md`, `.cursor/commands/{2d,3d}.md`, `.agents/skills/{2d,3d}/SKILL.md` e `.gemini/commands/{2d,3d}.toml`. Todos aceitam `<link-do-tiktok>`.
- `/3d` = `python factory.py 3d <link>` (Blender, **padrão único 100% 3D desde 29/12/2026 / 3 vídeos por dia desde 31/12/2026**, historinha original identificável + biblioteca de componentes `library/3d/`, sem os bonecos proibidos da seção 2.2). Vídeo original: `python factory.py 3d --original --slug <slug>` (a entrega ainda grava o `referenceUrl` do TikTok com o produto na cesta amarela). `/2d` = `python factory.py 2d <link>` só quando o 2D for pedido. Edição de alto nível: seção 2.4. Formatos drop/surpresa: seção 2.5. `audioUrl` opcional na entrega: seção 6.
- Antes de produzir 3D: `factory analyze <link>`, preencher `contracts/story.json` (`python3 tools/validate-story.py`) e validar a biblioteca (`python3 tools/validate-3d-library.py`). `factory blueprint <slug>` fica disponível para análise de produto ou modo 2D.
- Garimpo de referências: `python3 scripts/garimpo_videos_ia.py --out-dir /workspace/garimpo-ia --max-videos 20 --prefer-format 3d` (seção 2.3).
- Render 3D: RunPod com `RUNPOD_API_KEY`; `local-cpu` só fallback. Antigravity continua só na nuvem dele, nunca no RunPod.
- Guards: `python scripts/run-guards.py`. CI: `.github/workflows/factory-guards.yml`.

### 2.0.7 Feedback do app (01/01/2027, 22:42 BRT): sem animação ou câmera repetida, e CTA gritada
Registros: analytics/app-feedback.json. O Arthur descartou enxaguante-royal-echo-id-3d-v1 (motivo animacao-travada): a mesma animação recomeçava, como se voltasse a andar, e o mesmo zoom aparecia no boneco e depois nas bactérias. Pediu para gerar o vídeo de novo e para a CTA ser sempre um personagem gritando, mais alto, assustado e desesperado.

- Sem animação repetida: um clipe de movimento de um personagem (ciclo de caminhada, avanço, gesto) não pode recomeçar nem se repetir de forma visível. Cada ação declara clip, um id estável do clipe (ex.: walk_cycle, bacteria_approach). O mesmo clip não pode ser usado em ações seguidas do mesmo personagem, inclusive quando ele fica sem ação num beat intermediário. Não reinicie um ciclo no meio do plano.
- Sem efeito de câmera repetido: o mesmo efeito (o mesmo zoom, push-in ou outro) não pode voltar em beats consecutivos nem próximos (distância de até 2 beats), nem virar o movimento recorrente do vídeo. Varie os efeitos ao longo do vídeo.
- Limites do validador: tools/validate-acting-map.py reprova mapa novo quando o mesmo efeito de câmera aparece em beats a distância 1 ou 2; quando, com 6 ou mais beats, um único efeito passa de 30% dos beats; quando, com 6 ou mais beats, há menos de 5 efeitos distintos; e quando o mesmo clip se repete em ações seguidas do mesmo personagem. Mapas já em deliveries/ não são revalidados por esta regra.
- CTA sempre gritada por um personagem: a chamada final é falada por um personagem (bonequinho), gritando, mais alto, assustado ou desesperado. Não pode ser o narrador calmo. story.json e script.json declaram cta.delivery = "grito_desesperado", quem grita, a fala, e a voz com intensidade de grito, emoção assustada/desesperada e volume mais alto, em ElevenLabs eleven_v4. O personagem atua assustado/desesperado no mesmo beat. Continua proibida risada do ElevenLabs.
- Portões: tools/validate-story.py exige esse cta em história nova. Se contracts/script.json existir ao lado, também exige o mesmo cta e a última fala com essa entrega. tools/validate-delivery.py exige o cta da história em entrega 3D nova. A revisão /watch confere as duas regras e reprova se falharem.

### 2.0.8 Feedback do app (01/01/2027, 22:47 BRT): animação esquelética em todo ser vivo e cobertura visual total da narração
Registros: `analytics/app-feedback.json`. O Arthur descartou `probiotico-brightpet-caes-3d-v1` (motivos `outro`, `animacao-travada`) porque a animação estava muito robótica, sem animação esquelética nos seres vivos, e a narração falava que o cachorro lambia a pata sem mostrar o cachorro lambendo a pata em nenhum momento do vídeo.

- **Animação esquelética obrigatória em todo ser vivo:** todo personagem vivo (bonequinhos de massinha `char_clay_bonequinho_v1`, cachorros `char_clay_dog_rigged_v1`, gatos, qualquer animal ou criatura) **precisa** ter uma `ARMATURE` real no Blender (ossos para coluna/spine, pescoço, cabeça, membros, cauda e orelhas em animais, mandíbula/boca) e ser animado por `pose.bones` com overlapping/follow-through, transferência de peso e easing Bezier. Mover objetos rígidos inteiros (transformação em nível de objeto do corpo) ou girar blocos travados é **PROIBIDO** para seres vivos.
- **Componentes esqueléticos reutilizáveis:** `char_clay_bonequinho_v1` agora embute `ARMATURE` real (21 ossos) com animação por `pose.bones` (incluindo `animate_shout_desperate` para a CTA gritada); cachorros devem usar `char_clay_dog_rigged_v1` (30 ossos, incluindo patas articuladas, mandíbula, língua em 2 ossos para lamber a pata, orelhas e cauda em 3 ossos).
- **Tudo que a narração diz deve aparecer na tela:** toda ação, comportamento, objeto ou situação mencionada na narração precisa ser mostrada claramente na animação naquele momento (ex.: "o cachorro fica lambendo a pata" exige plano claro do cachorro levantando e lambendo a pata). Nunca narre uma ação que não está acontecendo na imagem.
- **Portões obrigatórios:** `contracts/acting-map.json` exige `motionStyle: "skeletal_rig"` (e `armature: true`) em todo ser vivo, proíbe `technique: "object_transform"` em seres vivos, exige `beats[].shows` em cada beat e `narrationCoverage[]` mapeando cada frase/ação narrada ao `beatId` que a mostra. `tools/validate-acting-map.py`, `tools/check-3d-acting-and-grounding.py` (auditoria real de `ARMATURE` e keyframes em `pose.bones` nas cenas `.blend`) e `tools/validate-delivery.py` bloqueiam violações em entregas novas. O `/watch` confere explicitamente os dois critérios e reprova se falharem.
- **Verificação visual antes do render (BrightPet v2):** a suavização não pode apagar a ação narrada. Antes do render completo, confira quadros de prévia no início, no meio e no fim de cada ação (por exemplo, coçar com a pata levantada, oferecer e comer um petisco, pular com as quatro patas fora do chão). Objetos entregues a outro personagem começam na mão de quem oferece e terminam no contato visível; se a ação não for óbvia sem ler a legenda, corrija a cena.

### 2.0.9 Biblioteca de estilos 3D, seleção obrigatória com rubrica fixa e ritmo/luz/legenda (02/01/2027)
Análise completa: `docs/ESTILOS_3D_E_ANALISE_YOUTUBE.md` (cruzamento de 3 referências YouTube de produção 3D com Claude/IA + feedback do app + revisões `/watch`).

- **Biblioteca de estilos 100% Blender (`library/styles/`):** catálogo em `library/styles/index.json` com 5 estilos 3D Blender (`clay-bonequinhos-cotidiano`, `chibi-escalada-comica`, `maquete-diorama-explicativo`, `orgao-objeto-personificado`, `desafio-curiosidade-absurda`). Todos obedecem às regras duras (100% Blender, produto só em fotos oficiais, animação esquelética em seres vivos, 100% cobertura da narração, câmera viva sem repetição, CTA gritada desesperada, zero IA de imagem/vídeo).
- **Etapa obrigatória de SELEÇÃO DE ESTILO antes de `story.json` e `acting-map.json`:** para cada novo vídeo 3D, avalie **pelo menos 3 estilos candidatos** usando a rubrica fixa de 6 critérios (soma = 100%): `product_fit` (25%), `hook_strength` (20%), `product_clarity` (15%), `production_cost_risk` (15%), `recent_variety` (15% — conferir últimas 5 entregas para evitar repetição) e `feedback_history` (10% — conferir `analytics/app-feedback.json` / `/api/feedback`).
- **Contrato obrigatório `contracts/style-choice.json`:** salve em `work/<slug>/contracts/style-choice.json` (e copie para `deliveries/<slug>/contracts/style-choice.json`), validando com `python3 tools/validate-style-choice.py work/<slug>/contracts/style-choice.json`. `tools/validate-delivery.py` bloqueia entregas 3D novas sem `contracts/style-choice.json` válido (entregas anteriores listadas em `config/deliveries_before_style_choice_20270102.json`).
- **Padrões de ritmo, luz, legenda e QA adotados da análise:**
  - **Cortes rápidos e sem chão vazio:** meta de **1,2–2,8 s por plano** (`pacingPlan.targetShotSecondsMax <= 3.0`), nunca repetir o mesmo ângulo/escala em sequência, e **mudar de cenário ou enquadramento principal antes de 15 s** (`sceneChangeBeforeSeconds <= 15`).
  - **Iluminação de 3 pontos:** Key (rosto/sujeito), Fill (sombras suaves) e Rim (recorte atrás do personagem para saltar na tela do celular).
  - **Legendas e áudio:** narração limpa de silêncios (~3,5–4 palavras/s), cortes e expressões travados na palavra de impacto, legendas curtas de 1–3 palavras com destaque de cor (branco = narrativa, amarelo = impacto, vermelho = choque/CTA) e SFX apenas para o que é visível na tela.
  - **Prévia rápida + teste no mudo:** renderizar prévia leve antes do 1080x1920 final e conferir no `/watch` se a história se entende **no mudo**, sem produto cortado na borda e sem texto atrás dos botões do TikTok.
