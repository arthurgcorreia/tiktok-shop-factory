<!-- Cópia gerada de AGENTS.md por scripts/sync_agent_docs.py. NÃO edite aqui: edite AGENTS.md. -->

# AGENTS.md — regras ÚNICAS para qualquer agente de código

Operação para qualquer IA (Claude, Grok, Gemini/Antigravity, Codex): [orchestrator/README.md](orchestrator/README.md). Comece por essa pasta; a `main` é a fonte da verdade.

Vale para Grok Bot, Claude Code, Gemini (Antigravity/Hydrogen), Cursor e qualquer outro agente. `CLAUDE.md`, `GEMINI.md` e `.cursor/rules/` são cópias/ponteiros deste arquivo: **edite só este** e rode `python scripts/sync_agent_docs.py`.

Dono: Arthur Gonçalves (perfil TikTok "Faro de Produtos"). Tudo em **português do Brasil**: docs, commits, mensagens e respostas. Fuso: America/Sao_Paulo.

## 0. Regra de entrega (inegociável)
**Toda implementação nova só conta como entregue depois de commitada E enviada (push) ao GitHub** (`github.com/arthurgcorreia/tiktok-shop-factory`, branch `main`) com mensagem de commit descritiva em pt-BR (o quê + por quê). Sem push = não entregue. Detalhes em `CONTRIBUTING.md`.
- Nunca commitar segredos (`.env`, chaves ElevenLabs/RunPod/Vercel/TikTok). Rode `python scripts/secret_scan.py` antes do commit.
- Nunca commitar `work/`, `.venv/`, `.tools/` (Blender), frames, vídeos de referência baixados ou renders.
- Antes de commitar: `python -m unittest discover -s tests` e `python -m unittest discover -s runpod/tests` passando.

### Entrega de vídeo (5 passos obrigatórios — sem pular nenhum)
Vídeo que não está no app não existe para o Arthur. Uma entrega de vídeo só está **PRONTA** quando TODOS estes 5 passos foram concluídos:
1. **QA passou de verdade**: `tools/validate-deliverable.mjs` e `tools/audio-qa.py` sem falhas (`factory qa <slug>` exit 0).
2. **Copiar para `deliveries/<slug>/`**: copie `work/<slug>/app/` (`video-web.mp4` até 8 MB, `cover.jpg`, `card.json`) mais `work/<slug>/deliverable.json` para `deliveries/<slug>/` no repo `tiktok-shop-factory` (nunca copie o master `video.mp4` grande nem nada de `work/`). Se o `.gitignore` bloquear `.mp4` ou `.jpg`, use `git add -f deliveries/<slug>/` **só** nessa pasta.
3. **Commit e push na `main`**: rode `git pull --rebase origin main` antes, faça o commit em pt-BR e `git push origin main`. Sem push, não conta.
4. **Fechar na fila**: marque o item na fila com o slug: `factory queue done <id> --slug <slug>` (se o vídeo não veio da fila, crie e assuma o item primeiro com `factory queue add` + `claim`).
5. **Comprovar ao Arthur**: no fim, mostre o **hash do commit** e o caminho **`deliveries/<slug>/`**.

**Proibido mexer no código do app ou fazer deploy na Vercel**: o Grok Bot vigia `deliveries/` e publica no app sozinho.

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
- **Grok Bot** trabalha na nuvem dele (o box do Grok Bot): desde 18/12/2026 o **RunPod GPU (A5000) é o padrão permanente** dos renders 3D; o Blender local-cpu no box do Grok Bot fica **apenas como fallback** (RunPod indisponível, sem `RUNPOD_API_KEY` ou falha), como diz a seção 8.
- O PC do Arthur não é máquina de produção de nenhum agente.

### Papéis

O orquestrador despacha um destes. O agente não troca de papel no meio da tarefa.

| Papel | Faz | Não faz |
|---|---|---|
| orquestrador | recebe o pedido, abre o worktree, despacha, confere, merge na `main`, push, fecha a fila | não preenche contrato, não edita cena, não commita no checkout principal |
| pesquisa | `contracts/research.json` e `factory research <slug>` | roteiro, cena, render |
| roteiro | `contracts/script.json` e `factory script <slug>` | blender, render |
| cenas | `blender/*_3d.py`, `factory blender`, `factory render --test` | render completo, outro slug |
| render | `factory render <slug>` (um só escritor em `frames/`) | editar regra, segundo render no mesmo `frames/` |
| audio | `factory voice`, `sfx`, `mix` | cena, regra |
| entrega | `factory qa`, copiar `deliveries/<slug>/`, commit do vídeo, `factory queue done` | código do app, deploy na Vercel |
| regras | `AGENTS.md`, docs, `python scripts/sync_agent_docs.py`, testes | produzir vídeo |

O despacho diz, por escrito: papel, caminho do worktree, branch, slug ou pedido, e "só trabalhe aí; push da branch; não toque no checkout principal". Operação da fila: `docs/GEMINI_ANTIGRAVITY.md`.

## 1. O que é
Um CLI (`factory`) que recebe um link de vídeo do TikTok e produz um vídeo novo no formato explicador 3D "como funciona", pronto para o app (PWA) do Arthur: vídeo, capa, termo de busca, legenda + hashtags, nome exato do produto e texto do botão. Fluxo e comandos: `README.md`. Contratos agente↔CLI: `docs/CONTRATOS.md`.

## 2. Formato do vídeo (sem desvio) — 3D é o PADRÃO

**Link de referência 3D vira vídeo 3D.** O `factory run <link>` produz no 3D do Blender por padrão. O modo 2D da `library/` (seção 10) é uma **opção secundária** e só roda com flag explícita (`--format 2d`), quando pedida.
Formato obrigatório desde 14/12/2026 — detalhes em `docs/FORMATO_3D_PADRAO.md` e `docs/PRE_RENDER_CHECKLIST.md`:
- **3D feito à mão no Blender** (4.5.x LTS, Cycles), estilo massinha fosco, luz de estúdio suave, câmera suave. Referência viral: @dicasdaloli.
- **Proibido gerar imagem ou vídeo com IA** (nada de GenerateImage/GenerateVideo/Veo/Sora/Midjourney/SD). Visual = geometria procedural no Blender + **fotos reais** do produto, sem textos/selos de marketplace.
- **Gancho em 2 s** (desde 15/12/2026): close 3D estranho + fala e título que entram **no meio da cena** (paradoxo concreto, como @curiio.lab: "Você escova os dentes todo dia."). **Proibido** abrir falando ou escrevendo "Como funciona o/a X?", "Você sabe como funciona...?", "Sabe como funciona...?" ou "Você sabia...?". Quem vê isso já identifica anúncio. O miolo continua explicando o mecanismo; só a abertura para de se anunciar. A leitura do Studio em 16/12/2026 (`analytics/LEARNINGS.md`) mede isso: todo vídeo postado perde 30–64% no primeiro segundo. O que segurou ~70% foi o close de um objeto que a pessoa já tem (tecido com bolinha, fibra suja do sofá). O que ficou em 36% foi a lente abstrata do projetor e a pergunta genérica de "kit".
- **Gancho de ferida emocional (obrigatório desde 16/12/2026, pedido do Arthur)**: todo vídeo mira o **ponto sensível, a ferida emocional e a insegurança REAL** de quem assiste (o espelho, a roupa que não serve, a foto que a pessoa evita, a vergonha, o "já tentei de tudo"). A abertura é **forte, direta e pode ser polêmica**, falando com o espectador em 2ª pessoa, para prender exatamente quem sente aquela dor. Modelo do Arthur: **"Eu sei que, quando você se olha no espelho, …"** (variações: "Eu sei que você evita…", "Eu sei que dói quando…"). Bater na ferida, sem ofensa gratuita, sem humilhar e sem promessa milagrosa: o vídeo acolhe e mostra a saída (mecanismo + produto). O visual dos 2 s continua sendo o close estranho da cena (ex.: o reflexo no espelho), com fala e título juntos. Vale para 3D e 2D, para o Grok Bot, o Antigravity e qualquer IA. No `script.json` (roteiros com `createdAt` ≥ 2026-12-17) o campo `painPoint` descreve a ferida e as primeiras palavras da fala têm que falar com "você"; o `factory script` reprova se faltar. As proibições acima ("Como funciona…", "Você sabe como funciona…", "Você sabia…") continuam valendo.
- **Personagem identificável (obrigatório desde 14/12/2026)**: um boneco de massinha 3D vivendo a dor EXATA de quem assiste (ex.: o magrinho de braço "palito" que perde pro pote de palmito), para a pessoa pensar "é eu!". Entra logo depois do gancho (até ~6 s) mostrando a dor, volta no meio (resultado/jeito errado) e aparece **resolvido** no fim (antes do CTA ou Dia 1 x Dia 30). Helper: `lib/blender/character3d.py`. Referência: @ashleyzinhaxz hand grip 30 dias (3,1 mi views; `factory analyze https://vt.tiktok.com/ZSGU5V9JN/`).
- Meio: **corte transversal** do mecanismo invisível, **resultado satisfatório**, **mito derrubado**, **jeito errado comparado**.
- **Produto real entra em ~75%** do vídeo (aceito 65–85%) como foto recortada + prova social "+X mil vendidos" (só com número REAL e fonte; sem número = sem selo, nunca inventar), depois como usar.
- Final: **seta animada para o carrinho** (canto inferior esquerdo) + **pergunta para comentar**.
- Ritmo: **troca visual a cada 2–3 s**; legendas de **1–2 palavras** por vez.
- Duração **45–60 s**, 30 fps de movimento real (cena parada com zoom é proibida). 1080x1920.

## 3. Voz
- Sempre ElevenLabs voz **Will** `CstacWqMhJQlnfLPxRG4`, modelo **eleven_v4** (o mais novo), seguindo as boas práticas do V4: audio tags (`[curious]`, `[excited]`, `[surprised]`, `[short pause]`), pontuação para ritmo, MAIÚSCULA rara para ênfase, **números por extenso em pt-BR**.
- Chave em `ELEVENLABS_API_KEY` (`.env`). Proibido trocar a voz sem ordem explícita do Arthur. Rejeitadas: Keren, Matheus, Diego, Paulo Radames, Lucas, Lendário.
- `eleven_v3` só se o V4 estiver fora do ar (`voice.allow_v3_fallback: true`), e fica registrado (`v4Unavailable`).

## 4. Efeitos sonoros (SFX v3, densidade)
Regras completas: `docs/SFX_STANDARD.md`.
- **Um som em CADA evento visual**: zoom in/out, crescer/encolher, surgir/sumir, pop-up, texto que aparece, transição/corte, impacto, rotação, slide, contador, golpes repetidos, partículas.
- No frame exato; **nenhum trecho > 3,5 s sem efeito**; a voz nunca é mascarada; mix final **-14 LUFS**.
- Fontes: `assets/sound-library/` primeiro; depois Openverse só **CC0/PDM/CC BY** (crédito registrado no manifest para BY; nunca NC, ND ou SA) via `tools/sfx-search.mjs`. Efeito sintetizado por código só em último caso. **Nada de efeito gerado por IA.**
- `tools/audio-qa.py` tem que PASSAR antes de entregar. Música é opcional.

## 5. Texto, legenda e botão
- **cartCta**: NOME DO PRODUTO EM CAIXA ALTA + " AQUI", até 30 caracteres. **Nunca "laranja"** nem cor/carrinho/botão.
- CTA falado: "toca em <produto> aqui embaixo".
- **Hashtags (obrigatório desde 15/12/2026)**: no máximo **5** por legenda — **exatamente uma `#tiktokshopbrasil`** e as demais tags grandes e ativas do nicho, com **50 mil posts ou mais** (**nunca abaixo de 15 mil**). **Nunca `#fyp`, `#viral`, `#foryou`** (nem `#fy`, `#parati`, `#pravoce`, `#foryoupage`).
- **Volume real antes de entregar (obrigatório)**: confira o volume real de **CADA** hashtag no TikTok pelo endpoint público `https://www.tiktok.com/api/challenge/detail/?challengeName=<tag>` (sem `#`), campo `stats.videoCount` (helper: `tools/check-hashtags.py`). Grave no `deliverable.json` (e no `contracts/script.json`) o número de posts de cada tag no campo `hashtagCounts` (ex.: `{"#tiktokshopbrasil": 1234567, "#dicasdecasa": 450000}`).
- Legenda curta (≤ ~100 caracteres sem as hashtags). Termo de busca = o termo REAL que o comprador digita.

## 6. O app (PWA) mostra SÓ
Vídeo (+ Salvar vídeo), capa (+ Salvar capa), termo de busca real, legenda + hashtags, nome exato do produto e texto do botão — tudo com cópia em um toque. **Sem URLs, sem dados falsos, nada técnico.** O `factory deliver` gera exatamente isso em `work/<slug>/app/card.json`. O app é PWA pessoal do iPhone, nunca App Store; o deploy é sempre na mesma URL da Vercel (fora deste repo).

## 7. Estratégia
- **Copiar o que converte**: pesquisar e adotar o que já funciona (vozes, ganchos, roteiros, formatos, efeitos). Nunca inventar do zero. Todo vídeo parte de uma referência analisada (`factory analyze`).
- **Vários vídeos do mesmo produto são permitidos e desejáveis**, sempre melhorando (slug `-v2`, `-v3`...). Priorizar tendências com muita gente produzindo e testar variações do produto em alta.
- Perfil "Faro de Produtos": nada com cachorro, nada genérico.
- Quando o Arthur dá exemplos, ele quer o princípio geral, não só aqueles casos.

## 8. Como trabalhar neste repo
- Um comando por estágio (`factory <estágio> <slug>`) ou o fluxo inteiro (`factory run <link>`). Estágios que pedem julgamento criativo (**research**, **script**, **blender**) param com exit code 3 e um contrato a preencher em `work/<slug>/contracts/`. **Não finja automação**: preencha o contrato de verdade, valide com o próprio estágio e siga.
- Fila compartilhada entre orquestradores: `factory queue add|list|claim|done|fail|release` (trava atômica). Veja `docs/GEMINI_ANTIGRAVITY.md`.
- Configuração única: `factory.config.yaml` (+ `.env`). Nunca escreva caminho absoluto de máquina no código (o projeto roda em macOS, Windows e Linux).
- Script de cenas: gerado de `templates/blender-3d-explainer/scenes_template.py`; caminhos sempre relativos a `ROOT`; registre todo movimento com `EV`/`EVF` (vira SFX).
- Ferramentas: `tools/validate-deliverable.mjs` (tem que PASSAR), `tools/check-hashtags.py`, `tools/audio-qa.py`, `tools/sfx-place.py`, `tools/motion-scan.py`, `tools/sfx-search.mjs`. Render: RunPod GPU A5000 (`runpod/`) é o padrão desde 18/12/2026 (pod sempre apagado; teto de custo); Blender local-cpu no box do Grok Bot só como fallback.
- **Render 3D (ordem obrigatória desde 18/12/2026; substitui a ordem de 16/12/2026), sempre com as configurações fixas do render aprovado: `720x1280`, `6 amostras`, `OIDN`, `--existing skip`** — **proibido reduzir resolução (ex.: `540x960`) ou amostras abaixo do padrão**.
  1. **1ª opção (padrão): RunPod GPU** — desde 18/12/2026 01:33 BRT, a pedido do Arthur, o RunPod é o padrão permanente dos renders 3D do Grok Bot. `factory render <slug>` usa o RunPod sem flag (`render.backend: runpod`; `auto` = runpod quando há `RUNPOD_API_KEY`). GPU padrão **RTX A5000**: primeiro community (~US$ 0,16/h), depois Secure Cloud (~US$ 0,27/h). Só a A5000 é preferida; sem vaga, aí sim a **A4000** e as outras OptiX mais baratas, por até 15 min. O pod se desliga sozinho no fim, em erro ou no teto (`max_usd 2`, `max_hours 3`). O saldo é limitado: confira o custo em `runpod/runs/<slug>-<data>/summary.json`.
  2. **2ª opção (fallback): Blender local-cpu no box do Grok Bot** (8 vCPU, sem GPU; `render.processes: 2` × `render.threads: 4`) — usado só quando a `RUNPOD_API_KEY` está ausente ou o RunPod falha (`render.runpod.fallback_local: true`; o local pula os frames já prontos). Também com `factory render <slug> --backend local-cpu`. Frames de teste (`--test`) continuam sempre locais.
  - Para completar um render local parado, pare antes o processo local (um só escritor em `frames/`) e rode com `--existing skip`. Detalhes: `runpod/README.md`.
- Antes de cada vídeo: ler `docs/PRE_RENDER_CHECKLIST.md`, `analytics/LEARNINGS.md` e `analytics/BASELINE.md`. O brief de research, roteiro e cenas recebe sozinho a seção "O que a retenção mostrou". Roteiro com `createdAt` a partir de 17/12/2026 reprova se as notas não disserem como o vídeo corrige os momentos fracos recorrentes (gancho em primeiro lugar). Entrega anterior a essa data não quebra.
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

## 10. Modo 2D opcional (secundário, só com flag) — padrão "2D v2 infográfico" desde 17/12/2026

O padrão continua sendo o 3D (seção 2). O 2D existe como opção secundária, para quando o Arthur pedir explicitamente. **Regras completas do 2D: `docs/FORMATO_2D_PADRAO.md`** (referência @achadinhostikkot, hand grip, 3,6 mi views; primeiro vídeo: `deliveries/hand-grip-2d-v1/`).

- **Como rodar:** `python factory.py run <link> --format 2d` (ou `factory scenes2d <slug>` e `factory render2d <slug>` num projeto 2D). Sem a flag, nada muda: `factory run` é 3D. **Não existem comandos `/2d` nem `/3d`** (conferido em 17/12/2026); não invente.
- **Densidade de elementos igual à do 3D (pedido do Arthur, 17/12/2026):** nada de cena simples ou imagem sem relação. Toda cena tem fundo escuro com grade/raios, medalhão de capítulo, e algo se mexendo (contador, brilho, pulso, ponteiro). Use no mínimo 6 das 8 peças da família `2d-v2-infografico`: `split-vs` (antes/depois com VS e contador), `day-timeline`, `hero-scene` (personagem de corpo inteiro segurando o objeto), `xray-mechanism` (raio-x com fibras, brilhos e rótulos), `gauge-meter`, `compare-items` (objetos do dia a dia), `product-scale` (recorte REAL + régua + selos) e `cta-pedestal` (pedestal, botão, seta curva ao carrinho e pergunta).
- **Sem buraco entre cenas:** cena que continua a anterior leva `"CONT": true`; entradas começam com opacidade de 0,35 a 0,45; o produto fica na tela sem interrupção do reveal até o fim. Revise os cortes quadro a quadro.
- **Números só reais e com fonte:** percentuais de força da referência viram texto qualitativo ("MAIS FORÇA"); sem venda real, nada de "+X vendidos".
- **Abordagem "Lego":** o vídeo é montado só com peças **validadas** de `library/pieces/<peça>/` (`piece.html` HyperFrames/GSAP + `manifest.json` com parâmetros, duração e eventos de SFX + `preview.mp4`). Compartilhados em `library/shared/` (`stage.*`, `character.*`) e props SVG em `library/props/`. O contrato é `work/<slug>/contracts/scenes2d.json` (peça e parâmetros por shot do `timeline.json`). O montador recusa peça que não passou no validador.
- **Validar peças:** `python tools/validate-pieces.py [peça ...]` renderiza cada peça (1080x1920, 30 fps) e confere duração, quadro não vazio, cor viva (nada pálido), movimento real e se todo movimento detectado pelo `motion-scan` tem SFX declarado. Grava `library/index.json` (hash da versão aprovada, que inclui `library/shared/`: mudou um compartilhado, revalide todas).
- **Render 2D:** HyperFrames (Chromium headless + ffmpeg) na nuvem de quem produz (Grok Bot na dele; Antigravity na dele). CLI: `TSF_HF_CLI` (caminho do `plugin-cli.mjs`) ou `npx hyperframes@0.10.46`. Saída `build-tmp/video_noaudio.mp4`, que segue o fluxo atual de `sfx`, `mix`, `qa` e `deliver`. O audio-qa tem que passar no master e no `app/video-web.mp4`.
- **Todas as outras regras valem igual:** gancho em 2 s sem "Como funciona" e mirando a ferida emocional ("Eu sei que, quando você se olha no espelho, …"), personagem identificável (2D, corpo inteiro), mecanismo, mito, jeito errado, produto REAL recortado em 65–85%, "+X vendidos" só com número real, seta para o carrinho + pergunta, troca a cada 2–3 s, legendas de 1–2 palavras (destaques em amarelo via `captionHighlights`), 45–60 s a 30 fps, nada de imagem ou vídeo gerado por IA, voz Will `eleven_v4`, SFX v3 (-14 LUFS, pico ≤ -1 dBTP), hashtags, cartCta e os 5 passos de entrega. O `deliverable.json` sai com `format: "2d-hyperframes"` e `checks.format2dLego` no lugar de `format3dExplainer`.
