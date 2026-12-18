# Render 3D na GPU do Runpod — padrão desde 18/12/2026 (RTX A5000)

> **Ordem desde 18/12/2026:** 1º **RunPod** GPU (padrão permanente do `factory render` do Grok Bot, a pedido do Arthur). 2º Blender **local-cpu** na infraestrutura de nuvem do Grok Bot, **só como fallback**: quando a `RUNPOD_API_KEY` está ausente ou o RunPod falha (`render.runpod.fallback_local: true`), ou quando pedido com `factory render <slug> --backend local-cpu`. GPU preferida: **RTX A5000** (community ~US$ 0,16/h, depois secure ~US$ 0,27/h); sem vaga, A4000 e as outras OptiX mais baratas. Configurações fixas: `--res 720x1280 --samples 6 --denoiser oidn --existing skip`. O pod se desliga sozinho. **O Antigravity nunca usa o RunPod**: ele renderiza só na nuvem dele.

Renderiza os frames de um vídeo 3D (Blender 4.5.17, Cycles + OptiX) numa 4090 alugada por hora e devolve os PNGs para a pasta normal `<projeto>/frames/<shot>/f_NNNN.png`. Depois é só rodar `compose.py`, o som e o validador como sempre — nada muda.

## O que o Arthur precisa fazer (uma vez)
1. Criar a conta em https://www.runpod.io e **depositar crédito** (o saldo é usado no render padrão; um vídeo custa de centavos a poucos dólares).
2. Criar a **API key**: Console → *Settings* → *API Keys* → *Create API Key* (permissão *All*, ou *Restricted* com Pods = Read/Write e Billing = Read). Copiar a chave (só aparece uma vez).
3. Opcional, recomendado: em *Billing* ligar a **recarga automática** (ex.: abaixo de US$ 5, adicionar US$ 10) e, em *Settings*, o **aviso de saldo baixo**. Saldo zero para as máquinas na hora.
4. Passar a chave para mim (formulário seguro) — ela vira a variável `RUNPOD_API_KEY`. Não precisa cadastrar chave SSH: o script cria uma chave temporária por execução.

## Um comando por vídeo
```bash
# RUNPOD_API_KEY no .env (nunca no git)
python runpod/render_on_runpod.py work/<slug> --res 720x1280 --samples 6 --denoiser oidn --existing skip
# pelo factory: ./factory render <slug>   (padrão RunPod desde 18/12/2026; sem RUNPOD_API_KEY ou se o RunPod falhar, cai para o local-cpu)
```
Padrão do comando direto: 1080x1920, 64 amostras. **Para ficar idêntico aos vídeos aprovados use `--res 720x1280 --samples 6 --denoiser oidn`** (é o que o `factory render` passa). Todos os shots do `timeline.json`. Os frames que já existem em outra resolução (ex.: os de 720p do render local) são **refeitos e substituídos**; os antigos vão para `frames_substituidos/`. Antes de gastar, o script renderiza 1 frame de teste localmente para confirmar que o pacote funciona.

Para ver o plano e as chamadas de API **sem gastar nada**: `--dry-run`. Opções úteis: `--shots s03,s05:10-20`, `--samples 32`, `--res 720x1280`, `--existing skip` (só o que falta), `--max-usd 1`, `--max-hours 1.5`, `--out-dir`, `--gpus "NVIDIA RTX A5000,NVIDIA RTX A4000"` (padrão).

## Escolha de GPU (fallback automático)
Tenta primeiro a RTX A5000 na nuvem comunitária e depois a A5000 na Secure Cloud. Se não houver vaga, tenta as outras GPUs com OptiX (A4000, 3090, 4080, L4, A40, 5000 Ada...), na comunidade e na Secure Cloud, da mais barata para a mais cara, sempre abaixo de `--max-rate` (US$ 0,90/h). Se nenhuma aceitar, espera e tenta de novo por até `--gpu-wait-min` (15 min). O preço de cada tentativa fica no log. `--cloud community` restringe à comunidade; `--no-fallback-gpus` usa só a lista de `--gpus`.

## O que acontece
empacota o projeto (`pack_project.py`) → confere saldo e preços → cria o pod (A5000 community, depois A5000 secure; se faltar, A4000 e as outras OptiX mais baratas, sempre com o preço no log) → espera o SSH → envia o pacote → o pod baixa o Blender 4.5.17 (sha256 conferido), liga OptiX e renderiza em blocos de 30 frames (retomável) → o script baixa os frames conforme ficam prontos e mostra progresso, ETA e custo → **termina o pod** → grava o custo (`runs/<slug>-<data>/summary.json` e `run.log`).

**O pod é sempre apagado**: no fim, em erro, em Ctrl-C, ao estourar o teto (`--max-hours 3` / `--max-usd 2`). Redes de segurança extras: o pod sai sozinho depois do render (`restarts NEVER + terminateOnExit`), tem `stopAt` e um relógio interno, e o script apaga qualquer pod com o mesmo nome. Se mesmo assim algum falhar, o log diz o id do pod e o link https://console.runpod.io/pods para apagar na mão.
Se der erro no meio, rode de novo o mesmo comando: ele só renderiza o que ainda falta.

## Arquivos
`render_on_runpod.py` (orquestrador) · `runpod_api.py` (cliente da REST API v2) · `transport.py` (SSH) · `pack_project.py` (empacotador; `--verify`) · `pod/` (`pod_bootstrap.sh`, `render_manager.py`, `blender_runner.py`) · `docs/openapi-v2.json` + `docs/API_NOTES.md` (contrato oficial usado) · `tests/`.
Testes (sem gastar nada): `python3 -m unittest discover -s tests -v` (com um venv com `jsonschema` e `asyncssh` valida o corpo do pod contra o OpenAPI oficial e o SSH real).

## Ainda não testado com a conta real
Criação do pod, OptiX dentro do container, o `/start.sh` da imagem `runpod/pytorch:2.4.0-py3.11-cuda12.4.1-devel-ubuntu22.04` e o IP público para SSH só dá para confirmar no primeiro render de verdade (se o OptiX não aparecer, o runner cai para CUDA e para o denoiser OIDN e avisa no log). Rode primeiro com `--shots s21:1-30` (1 s de vídeo, centavos) para validar.
