# Orquestrador Gemini (Antigravity + executores Hydrogen) no mesmo código e na mesma fila

O Gemini usa **exatamente o mesmo CLI e a mesma fila** que o Grok Bot. Não existe caminho paralelo: tudo passa por `factory` (Python, roda em macOS/Windows/Linux) e pelos contratos em `work/<slug>/contracts/`. Regras: `GEMINI.md` (= `AGENTS.md`).

O Antigravity lê o GitHub (`origin/main`), não o disco de outra sessão. A thread que recebe o pedido é o orquestrador: abre um worktree, despacha um papel padronizado (`AGENTS.md` › 0.1) e só dá a tarefa por feita depois do `git push origin main`.

```bash
git fetch origin
git worktree add .worktrees/<papel>-<assunto> -b agente/<papel>/<assunto> origin/main
```

O executor trabalha só nessa pasta, commita na branch e dá push dela. O orquestrador faz o merge na `main`, o push, e `git worktree remove`. Copie o `.env` para o worktree no disco (não commite). Não edite o checkout principal.

## Papéis
- **Orquestrador (Antigravity)**: pega um item da fila, roda os estágios automáticos, despacha executores para os estágios criativos, confere a validação e fecha o item.
- **Executores (Hydrogen)**: recebem UM contrato (pesquisa, roteiro ou cenas de alguns shots), preenchem e rodam o estágio correspondente para validar. Nunca mexem em outro `work/<slug>`.

## Ciclo por item
```bash
factory queue claim --worker gemini-antigravity      # imprime o item (JSON) ou "null" (exit 4 = fila vazia)
factory run <link-do-item> --slug <slug-opcional>      # padrão 3D; replica a referência; para em contrato (exit 3)
factory 3d --original --slug <slug>                    # vídeo original 3D (padrão desde 28/12/2026)
factory blueprint <slug>                               # análise cena a cena da referência
factory status <slug>                                  # mostra qual estágio espera e a mensagem
# ... executor preenche o contrato ...
factory run <slug>                                     # retoma de onde parou
factory queue done <id> --slug <slug> --worker gemini-antigravity   # ou: factory queue fail <id> --note "motivo"
```
Atalho: `factory run --next` faz claim + run e marca `done`/`failed` sozinho (se parar em contrato, o item fica `in_progress` com o mesmo dono).

## Comandos por estágio
| Estágio | Comando | Quem | Saída principal |
|---|---|---|---|
| analyze | `factory analyze <link> [--slug S]` | automático | `work/S/analysis/{metadata,analysis,transcript,cuts,sfx,motion-events}.json`, `contact_*.jpg` |
| blueprint | `factory blueprint S` | **executor** preenche `contracts/reference-blueprint.json` | blueprint ready |
| research | `factory research S` | **executor** preenche `contracts/research.json` | `research/research.json` |
| script | `factory script S` | **executor** preenche `contracts/script.json` + `narrationPlan` | `audio/vo_prompt.txt` |
| voice | `factory voice S` | automático (ElevenLabs eleven_v4, elenco da referência) | `audio/vo.wav`, `audio/tx/transcript.json` |
| blender | `factory blender S` | **executor(es)** modelam `blender/<slug>_3d.py` | `timeline.json`, `overlay.json`, `blender/jobs.json` |
| render | `factory render S [--test s05:40] [--backend local-cpu/local-gpu/runpod] [--shots s03,s04]` | automático | `frames/<shot>/f_NNNN.png` |
| compose | `factory compose S` | automático | `build-tmp/video_noaudio.mp4` |
| sfx | `factory sfx S` | automático (+ `contracts/sfx_adjust.json` opcional) | `audio/sfx_timeline.json`, `audio/out/{plan.json,mix.wav}` |
| mix | `factory mix S` | automático | `video.mp4`, `video-web.mp4`, `cover.jpg` |
| qa | `factory qa S` | automático (audio-qa + validador) | `deliverable.json`, `qa/audio/report.json` |
| deliver | `factory deliver S [--to <pasta-do-app>]` | automático | `app/card.json` + vídeo e capa |

Dica de paralelismo: as cenas são independentes por shot. O orquestrador pode dividir os `def sNN()` entre vários executores (ex.: s01–s07, s08–s14, s15–s21), cada um testando com `factory render S --test sNN:F`; depois **um só** processo roda `factory render S`.

## Como funcionam os contratos
- O estágio escreve o modelo com `"status": "draft"` e marcadores `<PREENCHER ...>` + um `BRIEF_*.md` ao lado. Exit code **3** = esperando agente.
- O executor preenche, troca para `"ready"` e roda o estágio: se faltar algo, a mensagem diz exatamente o quê (ex.: "cartCta deve ser NOME EM CAIXA ALTA + ' AQUI'").
- Formato completo: `docs/CONTRATOS.md`. Exemplo válido: `tests/fixtures/extratora-wap-3d-v1/`.
- `work/<slug>/state.json` guarda o status de cada estágio (`done`, `waiting_agent`, `failed`, `dry_run`) com mensagem e horário.

## Fila compartilhada e travas
- Arquivo: `queue/queue.json` (pasta configurável em `paths.queue_dir` / `TSF_QUEUE_DIR`). Status: `pending → in_progress → done | failed` (`release` devolve para pending).
- Toda escrita acontece sob a trava `queue/.lock`, criada de forma atômica (`O_CREAT|O_EXCL`). Quem não consegue a trava espera (até 60 s). Trava com mais de `queue.lock_stale_minutes` (15) é considerada abandonada e removida.
- `claim` é atômico: dois orquestradores nunca pegam o mesmo item (há teste com 3 processos disputando 12 itens).
- **Mesma máquina / pasta compartilhada local**: funciona direto.
- **Máquinas diferentes** (ex.: Grok Bot no servidor e Gemini no computador do Arthur): ligue `queue.git_sync: true`. Cada `add/claim/done` faz `git pull --rebase` → altera sob trava → `commit` → `push`; se o push for rejeitado (o outro mexeu antes), desfaz e tenta de novo (até 5x). A fila vira histórico auditável no git. Não use pasta sincronizada por Google Drive/Dropbox para a trava (não é atômica).

## Evitando colisões entre os dois orquestradores
1. Cada um tem nome próprio: `TSF_WORKER=gemini-antigravity` / `TSF_WORKER=grok-bot` (ou `queue.worker_name`).
2. Cada tarefa num worktree próprio (`.worktrees/<papel>-<assunto>`). Ninguém edita o checkout principal.
3. Só trabalhe em `work/<slug>` de item que **você** pegou (`claimedBy`). O `factory queue list` mostra o dono. O `work/` do worktree não é o do outro agente.
4. Slugs únicos: o `analyze` cria `<produto>-3d-vN` com o próximo N livre; para variações do mesmo produto use `--slug produto-3d-v2`.
5. Render pesado: o Antigravity renderiza **só na nuvem dele** (`factory render <slug> --backend local-cpu`), nunca no PC do Arthur e nunca no RunPod. Um render por máquina (`render.processes` já paraleliza). Um só escritor em `frames/`.
6. Código e docs: branch `agente/<papel>/<assunto>`, push da branch, merge na `main` pelo orquestrador, `git pull --rebase` antes do push da `main`, testes passando (`CONTRIBUTING.md`). `work/` nunca vai pro git. Sem push na `main`, o Antigravity não vê.

## Onde ficam as saídas
`work/<slug>/` (fora do git): `analysis/`, `contracts/`, `research/`, `assets/`, `audio/`, `blender/`, `frames/`, `build-tmp/`, `qa/`, `video.mp4`, `video-web.mp4`, `cover.jpg`, `deliverable.json`, `app/card.json`. Vídeos de referência baixados: `work/_refs/<id>/`.

## Variáveis de ambiente
| Variável | Para quê |
|---|---|
| `ELEVENLABS_API_KEY` | voz (obrigatória para `voice`) |
| `RUNPOD_API_KEY` | render 3D padrão no RunPod (qualquer IA, exceto Antigravity, que usa local-cpu na nuvem dele). Ver `docs/RUNPOD.md` |
| `BLENDER_BIN`, `FFMPEG_BIN`, `FFPROBE_BIN`, `NODE_BIN` | caminhos das ferramentas (se a detecção automática não achar) |
| `TSF_CONFIG` | outro `factory.config.yaml` |
| `TSF_WORK_DIR`, `TSF_QUEUE_DIR`, `TSF_APP_EXPORT_DIR` | pastas |
| `TSF_RENDER_BACKEND`, `TSF_RENDER_SAMPLES`, `TSF_RENDER_RESOLUTION` | render |
| `TSF_WORKER`, `TSF_QUEUE_GIT_SYNC` | fila |
| `TSF_WHISPER_MODEL`, `TSF_HF_CLI` | transcrição (faster-whisper / HyperFrames opcional) |

## Exit codes
`0` ok · `1` erro · `3` esperando contrato do agente · `4` fila vazia (claim) · `130` interrompido.
