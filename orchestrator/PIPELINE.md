# Pipeline de ponta a ponta

Comandos reais do CLI `factory` (`python factory.py …`). Detalhe de cada estágio: [docs/GEMINI_ANTIGRAVITY.md](../docs/GEMINI_ANTIGRAVITY.md). Formato do vídeo: [AGENTS.md](../AGENTS.md) e [docs/FORMATO_3D_PADRAO.md](../docs/FORMATO_3D_PADRAO.md). Checklist: [docs/PRE_RENDER_CHECKLIST.md](../docs/PRE_RENDER_CHECKLIST.md).

Antes de começar: `git pull --rebase origin main` e leia `analytics/LEARNINGS.md`.

## Fila

A fila remota é a API do app. O CLI chama `GET/POST /api/queue` e `POST /api/queue/claim` em `FACTORY_QUEUE_URL` (padrão `https://tiktok-shop-app-eta.vercel.app`) quando `FACTORY_QUEUE_TOKEN` está definido. Sem o token, a fila é o arquivo local `queue/queue.json`.

```bash
python factory.py queue backend
```

`remote` ou `local`. O token vai só no cabeçalho `Authorization`. Não imprima, não versione.

`FACTORY_QUEUE_AGENT` é `grok` ou `antigravity`. Se não estiver definida, o CLI deduz de `--worker` / `TSF_WORKER` (nome com "antigravity" ou "gemini" vira `antigravity`; o resto vira `grok`).

```bash
python factory.py queue list
python factory.py queue claim --worker grok-bot
python factory.py queue heartbeat <id> --worker grok-bot
python factory.py queue agents
```

No item em andamento, `factory queue heartbeat <id>` a cada poucos segundos (até ~30 s). Reserva sem batida por mais de 30 minutos pode ser assumida de novo. Atalho que faz claim e roda: `python factory.py run --next`.

PowerShell, token fora do texto puro:

```powershell
$sec = Read-Host FACTORY_QUEUE_TOKEN -AsSecureString
$ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
try { $env:FACTORY_QUEUE_TOKEN = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr) }
finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
$env:FACTORY_QUEUE_AGENT = "grok"
python factory.py queue backend
```

Bash: `read -rs FACTORY_QUEUE_TOKEN; export FACTORY_QUEUE_TOKEN`.

## Produção

Um item da fila tem `link` (vídeo de referência, não é o post publicado) e, depois, `slug`.

```bash
python factory.py run <link> --slug <slug>
python factory.py status <slug>
python factory.py run <slug>
```

Exit 3 = contrato para preencher (`work/<slug>/contracts/`). Exit 0 = estágios automáticos acabaram. Não finja o contrato: preencha e rode o estágio de novo.

| Estágio | Comando |
|---|---|
| análise | `python factory.py analyze <link>` |
| pesquisa | `python factory.py research <slug>` |
| roteiro | `python factory.py script <slug>` |
| voz Will V4 | `python factory.py voice <slug>` |
| cenas | `python factory.py blender <slug>` |
| render | `python factory.py render <slug>` (RunPod padrão desde 18/12/2026, GPUs econômicas RTX 3070 e outras baratas desde 23/12/2026; fallback local-cpu na nuvem do Grok Bot; Antigravity: `--backend local-cpu` na nuvem dele) |
| compor | `python factory.py compose <slug>` |
| SFX | `python factory.py sfx <slug>` |
| mix | `python factory.py mix <slug>` |
| QA | `python factory.py qa <slug>` |
| pacote do app | `python factory.py deliver <slug>` |

Frame de teste antes do render completo: `python factory.py render <slug> --test s01:20`. Um só escritor em `frames/`.

Render 3D: 1º RunPod GPU econômica, RTX 3070 e outras baratas (RunPod padrão desde 18/12/2026, fila econômica desde 23/12/2026; 720x1280, 6 amostras, OIDN, `--existing skip`); 2º local-cpu só como fallback quando falta a RUNPOD_API_KEY ou o RunPod falha. O Antigravity nunca usa o RunPod nem o PC do Arthur.

## Comandos /3d e /2d

- `/3d` (só se o Arthur pedir 3D): `python factory.py 3d <link>`.
- Vídeo original, sem referência (2D, padrão atual): `python factory.py 2d --original --slug <slug>`.
- `/2d` (padrão atual desde 25/12/2026): `python factory.py 2d <link>` ou `python factory.py run <link> --format 2d`.

`/2d` troca `blender`/`render`/`compose` por `scenes2d` (contrato `contracts/scenes2d.json`, só peças validadas de `library/pieces/`) e `render2d` (HyperFrames 1080x1920 30 fps). Depois segue `sfx`, `mix`, `qa`, `deliver`. Validar peças: `python tools/validate-pieces.py`. Padrão visual obrigatório do 2D (desde 17/12/2026): [docs/FORMATO_2D_PADRAO.md](../docs/FORMATO_2D_PADRAO.md), família de peças `2d-v2-infografico`. Textos dos comandos: `docs/commands/`.

## QA de áudio

`python factory.py qa <slug>` tem que sair 0. Ele roda `tools/audio-qa.py` e `node tools/validate-deliverable.mjs` na pasta do projeto. Os dois têm que passar. Relatório: `work/<slug>/qa/audio/report.json` com `"passed": true`.

## Entrega

Copie para `deliveries/<slug>/` só isto: `work/<slug>/app/video-web.mp4` (até 8 MB), `cover.jpg`, `card.json` (com `referenceUrl` do TikTok), mais `work/<slug>/deliverable.json`. Não copie o `video.mp4` master nem o resto de `work/`. O `factory deliver` também deixa `timeline.json` e `scene-plan.json` nessa pasta quando eles existem, para a retenção mapear a cena.

Se o git ignorar `.mp4` ou `.jpg`, force só essa pasta: `git add -f deliveries/<slug>/`.

```bash
git pull --rebase origin main
git add -f deliveries/<slug>/
git commit -m "chore(deliveries): entrega video <slug>"
git push origin main
python factory.py queue done <id> --slug <slug>
```

Se o vídeo não veio da fila: `python factory.py queue add <link>` e `python factory.py queue claim`, depois o `done`. Mostre o hash do commit e o caminho `deliveries/<slug>/`.

Proibido: postar no TikTok, mexer no app, deploy na Vercel.
