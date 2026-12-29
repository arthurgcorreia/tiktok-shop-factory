# TikTok Shop Factory

Fábrica de vídeos para o TikTok Shop do perfil **Faro de Produtos**: você passa o link de um vídeo viral do TikTok, analisa a referência cena a cena e produz um vídeo novo que **replica a construção do original**. Desde 28/12/2026 o padrão é **3D** (Blender). O 2D fica disponível quando pedido. Voz ElevenLabs `eleven_v4` (Will só como padrão), SFX em cada movimento, música (exceto Aura Drop: somente música, com edição nas batidas — `AGENTS.md` › 2.5) e produto só em foto original. Sai pronto para o app: vídeo, capa dedicada, legenda com hashtags e o link do vídeo de referência do TikTok.

```bash
./factory run https://vt.tiktok.com/XXXXXXX/          # macOS/Linux
factory.cmd run https://vt.tiktok.com/XXXXXXX/        # Windows
python factory.py run https://vt.tiktok.com/XXXXXXX/  # qualquer sistema
```

Regras do projeto (para pessoas e agentes de IA): **[AGENTS.md](AGENTS.md)**. Toda mudança só conta depois de commit + push: **[CONTRIBUTING.md](CONTRIBUTING.md)**.

## Pré-requisitos
| Item | Versão | Para quê | Como instalar |
|---|---|---|---|
| Python | 3.10+ (testado em 3.13) | CLI, análise, áudio, composição | python.org / `brew install python` / `winget install Python.Python.3.13` |
| Blender | **4.5.x LTS** (testado 4.5.17) | cenas 3D e render (Cycles) | `python scripts/setup.py --blender` (baixa o portátil para `.tools/`) |
| ffmpeg + ffprobe | 6+ (testado 7.1) | cortes, áudio, encode | `brew install ffmpeg` / `winget install Gyan.FFmpeg` / `sudo apt install ffmpeg` (o setup tenta sozinho) |
| Node.js | 18+ (testado 24) | validador e busca de SFX | nodejs.org / `brew install node` / `winget install OpenJS.NodeJS.LTS` |
| Pacotes Python | ver `requirements.txt` | numpy, scipy, pillow, opencv-python-headless, librosa, soundfile, pyloudnorm, matplotlib, jiwer, pyyaml, **yt-dlp**, **faster-whisper** | `python scripts/setup.py` (cria `.venv`) |
| Fonte Noto Color Emoji | 2.x | emojis das pílulas | `python scripts/setup.py --fonts` (Baloo 2 já vem no repo) |
| Chave ElevenLabs | — | voz Will `CstacWqMhJQlnfLPxRG4`, modelo `eleven_v4` | `.env` → `ELEVENLABS_API_KEY` |
| Chave RunPod (opcional) | — | render 3D padrão (GPU econômica RTX 3070 e outras baratas) desde 18/12/2026; sem a chave, fallback local-cpu | `.env` → `RUNPOD_API_KEY` — ver `runpod/README.md` |
| Git | 2.30+ | versionamento (obrigatório para entregar) | git-scm.com |

Opcionais: GPU NVIDIA/AMD/Apple Silicon para `render.backend: local-gpu`; `demucs` para separar voz/efeitos na análise (`pip install demucs`); vendors de áudio (`python scripts/fetch_vendor.py`, ver `vendor/MANIFEST.md`).

## Instalação
```bash
git clone https://github.com/arthurgcorreia/tiktok-shop-factory.git
cd tiktok-shop-factory
python scripts/setup.py --all        # .venv + pacotes + Blender 4.5 + fontes + ffmpeg (quando possível) + hooks
#   macOS/Linux: ./scripts/setup.sh --all      Windows (PowerShell): .\scripts\setup.ps1 --all
git config core.hooksPath .githooks  # ou: bash scripts/install-hooks.sh
cp .env.example .env                 # Windows: copy .env.example .env  — e coloque as chaves
./factory doctor                     # confere tudo; "TUDO PRONTO" no fim
```
Os hooks em `.githooks/` rodam `python scripts/run-guards.py` no commit e no push. O mesmo conjunto entra no GitHub Actions `factory-guards.yml`.
O setup nunca precisa de admin: o Blender vai para `.tools/` e os pacotes para `.venv/` (ambos fora do git). Para usar um Blender já instalado, defina `tools.blender` em `factory.config.yaml` ou `BLENDER_BIN` no `.env`.

## Rodando no Cursor
1. **Clonar**: no Cursor, *File → Clone Repository…* (ou `git clone https://github.com/arthurgcorreia/tiktok-shop-factory.git` no terminal integrado) e abra a pasta.
2. **Regras automáticas**: o Cursor carrega `.cursor/rules/` sozinho (aponta para o `AGENTS.md`). O agente do Cursor já sabe o formato, a voz, as regras de hashtag/botão e que precisa commitar + dar push.
3. **Setup**: no terminal do Cursor (*Terminal → New Terminal*):
   - macOS/Linux: `./scripts/setup.sh --all`
   - Windows: `.\scripts\setup.ps1 --all` (se o PowerShell bloquear: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`)
   - Selecione o interpretador `.venv` quando o Cursor perguntar (*Python: Select Interpreter*).
4. **Chaves**: copie `.env.example` para `.env` e preencha `ELEVENLABS_API_KEY` (e `RUNPOD_API_KEY` se for usar a nuvem). O `.env` nunca vai pro git.
5. **Conferir**: `./factory doctor` (Windows: `factory.cmd doctor`).
6. **Rodar com um link**: `./factory run https://vt.tiktok.com/XXXXXXX/`. Quando parar com "PAUSADO em 'script'" (ou research/blender), peça ao agente do Cursor: *"preencha o contrato de work/<slug>/contracts/ seguindo o brief e rode factory run <slug>"*. Repita até "FIM".
7. **Ajustar**: tudo que muda entre máquinas fica em `factory.config.yaml` (caminhos, voz, backend de render, amostras, resolução). Ex.: Mac com Apple Silicon → `render.backend: local-gpu` (usa Metal); PC com NVIDIA → `local-gpu` (OptiX/CUDA); sem GPU → `local-cpu` ou `runpod`.

## Como rodar
```bash
./factory 3d <link>                  # comando universal /3d (padrão desde 28/12/2026)
./factory 3d --original --slug <slug>  # vídeo original 3D
./factory 2d <link>                  # comando universal /2d (só quando o 2D for pedido)
./factory blueprint <slug>           # análise cena a cena da referência
./factory run <link>                 # fluxo completo, retomável (para em contratos do agente com exit 3)
./factory run <slug>                 # retoma um projeto
./factory run <link> --dry-run       # mostra tudo que faria, sem baixar/gastar/renderizar
./factory run --from-analysis examples/ref-analyses/ref4 --dry-run   # dry-run com análise pronta
./factory status [slug]              # onde parou e o próximo comando
./factory <estágio> <slug>           # analyze | research | script | voice | blender | render | compose | sfx | mix | qa | deliver
./factory render <slug> --test s05:40          # 1 frame de teste
./factory render <slug>                        # RunPod GPU econômica (padrão desde 18/12/2026; RTX 3070 e outras baratas desde 23/12/2026); local-cpu só como fallback (ou --backend local-cpu)
./factory queue add <link> [--priority 5]      # fila compartilhada
./factory queue list | claim | done <id> | fail <id> | release <id>
./factory run --next                           # pega o próximo da fila e roda
./factory config                               # configuração resolvida + ferramentas detectadas
```

## O fluxo completo
| # | Estágio | Automático? | O que faz |
|---|---|---|---|
| 1 | **analyze** | sim | `yt-dlp` baixa a referência (fica em `work/_refs/`), metadados (views, likes, autor, legenda), **âncora do produto** do TikTok Shop, folhas de contato (1 frame/s), cortes (ffmpeg scene), transcrição com tempo por palavra (faster-whisper), densidade de efeitos (librosa), movimentos (motion-scan), loudness → `analysis/analysis.json` |
| 2 | **blueprint** | **agente** | `contracts/reference-blueprint.json`: gancho, estilo, personagens, cenários, paleta, câmera, cortes, legendas, narrativa, vozes e som da referência |
| 3 | **research** | **agente** | nome exato no TikTok Shop BR, vendas só com fonte real (ou nenhuma), preço, tendência, fotos reais e recortes |
| 4 | **script** | **agente** | roteiro que replica a referência (140–170 palavras, audio tags V4) + `narrationPlan` (1–3 vozes, emoção, entonação, pausas, ênfases). Sem frase fixa (`analytics/GANCHOS.md`) |
| 5 | **voice** | sim | ElevenLabs `eleven_v4` no elenco do roteiro (Will só como padrão; `voiceSegments`; guia `--guide`) → `atempo` + loudnorm -16 → palavras alinhadas |
| 5 | **blender** | sim + **agente** | gera `timeline.json` (cortes nas palavras), `overlay.json`, jobs de render e o esqueleto das cenas; o agente modela cada shot |
| 6 | **render** | sim | RunPod GPU econômica (`runpod/`, padrão desde 18/12/2026); Blender local-cpu em blocos retomáveis só como fallback |
| 7 | **compose** | sim | frames + legendas 1 palavra + pílulas + ícones + seta → vídeo sem áudio 1080x1920 |
| 8 | **sfx** | sim | eventos visuais (cenas + overlay + motion-scan) → `sfx-place.py` (SFX v3, um efeito por evento) → mix -14 LUFS |
| 9 | **mix** | sim | junta áudio, gera `video-web.mp4` (≤ 8 MB) e `cover.jpg` |
| 10 | **qa** | sim | `deliverable.json` + `audio-qa.py` + `validate-deliverable.mjs` (tem que PASSAR) |
| 11 | **deliver** | sim | `work/<slug>/app/card.json` + vídeo + capa (e copia para `paths.app_export_dir` se configurado) |

Contratos dos estágios de agente: `docs/CONTRATOS.md`. Orquestrador Gemini: `docs/GEMINI_ANTIGRAVITY.md`.

## Entrega no app
O app (PWA pessoal no iPhone) mostra **só**: vídeo (+ Salvar vídeo), capa (+ Salvar capa), legenda + hashtags e o link do vídeo de referência do TikTok — cópia em um toque. O Arthur abre esse vídeo para adicionar o produto exato pela cesta amarela. O `factory deliver` gera:
```json
{ "id": "<slug>", "video": "video-web.mp4", "cover": "cover.jpg", "caption": "... #tiktokshopbrasil ...",
  "referenceUrl": "https://vt.tiktok.com/XXXXXXX/",
  "audioUrl": "https://www.tiktok.com/music/nome-do-som-123",
  "audioLabel": "nome do som" }
```
`audioUrl` e `audioLabel` são opcionais: entram só quando o vídeo reutiliza um som do TikTok. Entrega sem esses campos continua válida.
`productName` e `cartCta` seguem no `deliverable.json` para produção e QA. `card.json` antigo com `searchTerm`, `productName` ou `cartCta` continua válido. Entrega nova exige `referenceUrl` real do TikTok e não usa Creator Search Insights.
Toda pasta `deliveries/<slug>/` na `main` é publicada sozinha no app único `https://tiktok-shop-app-eta.vercel.app` (repo `github.com/arthurgcorreia/tiktok-shop-app`), sem separar por IA. Copiar para o projeto do app: `./factory deliver <slug> --to <pasta-de-assets-do-app>` (ou `paths.app_export_dir`). O deploy do app (Vercel, sempre a mesma URL) acontece no repositório do app, não aqui.
Capa: `docs/CAPA_PADRAO.md`. RunPod: `docs/RUNPOD.md`.

## Retenção, todo dia (local ou na nuvem)

O `main` já traz a rotina. Ela é obrigatória em todo vídeo: o brief de research, roteiro e cenas lê `analytics/LEARNINGS.md` e `analytics/BASELINE.md`. Relatórios em `analytics/<slug>/insights.md`. Agenda: GitHub Actions, 09:00 America/Sao_Paulo (12:00 UTC). Sem os secrets o job não falha: grava `analytics/STATUS.md` dizendo que espera credencial/aprovação da API.

Secrets (nomes exatos): `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET`, `TIKTOK_REFRESH_TOKEN`, `TIKTOK_BUSINESS_ID`. No GitHub: Settings → Secrets and variables → Actions. Na máquina, o redirect é `TIKTOK_REDIRECT_URI` (https, termina em `/`).

Bash:

```bash
read -rs TIKTOK_CLIENT_KEY; export TIKTOK_CLIENT_KEY; echo
read -rs TIKTOK_CLIENT_SECRET; export TIKTOK_CLIENT_SECRET; echo
read -rs TIKTOK_REFRESH_TOKEN; export TIKTOK_REFRESH_TOKEN; echo
read -rs TIKTOK_BUSINESS_ID; export TIKTOK_BUSINESS_ID; echo
python factory.py insights backfill
python factory.py insights daily
python factory.py insights import curva.json
```

PowerShell (o valor não aparece na tela e não vai para o histórico como texto puro):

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
python factory.py insights backfill
python factory.py insights daily
```

Setup único: app em https://business-api.tiktok.com/ , formulário Accounts API Access (desde 20/03/2026), escopos `video.list` e `video.insights`, `python factory.py insights auth` e depois `python factory.py insights auth --code CODIGO`. O código imprime o refresh token e o open_id. Não commite. Enquanto a API não aprova, `factory insights import` aceita o JSON/CSV do Studio (formato em `AGENTS.md`) e gera o mesmo baseline.

## Estrutura de pastas
```
factory, factory.cmd, factory.py   entrada do CLI (POSIX, Windows, qualquer)
factory.config.yaml                configuração única (caminhos, voz, render, análise, fila)
tsf/                               código do CLI: config, analyze, produce (research/script/voice/blender/render), post (compose/sfx/mix/qa/deliver), queue, doctor, contracts
lib/blender/                       clay3d.py, clay_studio3d.py, diorama3d.py, clay_actor3d.py (padrão 3D v3) e overlay_lib.py
lib/compose/compose.py             composição genérica frames + overlay
tools/                             validate-deliverable.mjs, validate-delivery.py, validate-cover.py, check-instruction-parity.py, audio-qa.py, sfx-place.py, motion-scan.py, sfx-search.mjs, tiktok_insights/
runpod/                            render 3D padrão em GPU econômica (RTX 3070 e outras baratas) (+ testes com API falsa)
library/                           modo 2D opcional: peças HyperFrames validadas (tools/validate-pieces.py)
templates/                         blender-3d-explainer/scenes_template.py, contracts/BRIEF_*.md, hyperframes-starter (legado)
assets/                            sound-library/ (efeitos + licenças), music/, fonts/
examples/                          vídeos aprovados (scripts de cena, timeline, deliverable, SFX) + análises de referência
docs/                              FORMATO_3D_PADRAO, SFX_STANDARD, PRE_RENDER_CHECKLIST, CONTRATOS, GEMINI_ANTIGRAVITY
qa-tests/                          testes ponta a ponta do SFX v3
tests/                             testes do factory (+ fixtures do vídeo aprovado)
scripts/                           setup.py/.sh/.ps1, secret_scan.py, sync_agent_docs.py, fetch_vendor.py, install-hooks.sh, run-guards.py
.githooks/                         pre-commit e pre-push (git config core.hooksPath .githooks)
.claude/commands/                  /3d e /2d para o Claude Code (espelho de docs/commands/)
queue/                             fila compartilhada (queue.json fica fora do git, salvo com git_sync)
vendor/                            MANIFEST.md (vendors baixados por script)
.cursor/rules/                     regras do Cursor (apontam para AGENTS.md)
work/                              (fora do git) um projeto por vídeo
```

## Testes
```bash
python -m unittest discover -s tests -v         # config, contratos, fila concorrente, dry-run, regressão da timeline, harness do Blender
python -m unittest discover -s runpod/tests -v  # RunPod com API falsa (+ render real mínimo se houver Blender)
bash qa-tests/sfx-v3/run.sh                     # SFX v3 ponta a ponta (macOS/Linux)
```

## Arquivos grandes e licenças
- No git: código, docs, configs, templates, testes, exemplos pequenos, a biblioteca de efeitos (~12 MB, WAV+MP3 normalizados), a música de fundo (~2 MB) e a fonte Baloo 2 (OFL).
- Fora do git (baixados por script): Blender (`.tools/`), fonte Noto Color Emoji (OFL), vendors `earshot` (MIT) e `clipwing real-sfx` — ver `vendor/MANIFEST.md` e `scripts/fetch_vendor.py`.
- Nunca no git: `.env`, `.venv/`, `work/` (frames, renders, vídeos de referência baixados).
- Licenças dos efeitos: `assets/sound-library/MANIFEST.md` e `manifest.json` (Mixkit, Freesound CC0, Openverse CC0/PDM/BY com crédito).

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
