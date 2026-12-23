# RunPod depois de clonar o repositório

Qualquer IA ou pessoa que clonar `tiktok-shop-factory` usa o mesmo render 3D: **RunPod GPU** como padrão, `local-cpu` só como fallback.

O Antigravity **não** usa o RunPod: ele renderiza com `factory render <slug> --backend local-cpu` na nuvem dele.

## 1. Clonar e instalar
```bash
git clone https://github.com/arthurgcorreia/tiktok-shop-factory.git
cd tiktok-shop-factory
git config core.hooksPath .githooks
python scripts/setup.py --all
cp .env.example .env
```

## 2. Chave (nunca no git)
1. Crie a conta em https://www.runpod.io e deposite crédito.
2. Console → Settings → API Keys → Create API Key.
3. Coloque a chave **só** no `.env` ou na variável de ambiente `RUNPOD_API_KEY`.
4. Nunca cole a chave em commit, issue, log ou comando com o valor visível.

```bash
# .env (arquivo local, fora do git)
RUNPOD_API_KEY=
ELEVENLABS_API_KEY=
```

Confira sem imprimir o valor:
```bash
./factory doctor
python factory.py config
```

## 3. Render 3D
Configuração fixa dos vídeos aprovados: `720x1280`, `6` amostras, `OIDN`, `--existing skip`. Proibido baixar resolução ou amostras.

```bash
factory render <slug> --test s01:20          # frame de teste, sempre local
factory render <slug>                       # padrão: RunPod
factory render <slug> --backend runpod      # explícito
factory render <slug> --backend local-cpu   # fallback (sem chave, falha do RunPod, ou Antigravity)
```

GPU padrão: desde 23/12/2026 05:25 BRT, a pedido do Arthur ("use uma máquina bem barata mas que já seja melhor que rodar localmente"), a GPU padrão é a fila **econômica** do RunPod: RTX 3070 (~US$ 0,13/h) → RTX A5000 (~US$ 0,16/h) → RTX A4000 (~US$ 0,17/h community / US$ 0,25/h secure) → RTX 3080 / 3080 Ti / A4500 / 4070 Ti / 4000 Ada. Todas são bem mais rápidas que o local-cpu e custam centavos por vídeo. A escolha tenta primeiro a **Community Cloud** (mais barata por hora), da GPU econômica de menor preço real para a maior, e só depois a Secure Cloud, também pelo menor preço. Se nenhuma da fila econômica tiver vaga, o fallback automático usa só **RTX 3090 / 3090 Ti**; GPUs caras (RTX 4090, 4080, 5080, 5090, A6000, A40, L40...) nunca entram automaticamente, para não estourar o saldo. Espera por vaga por até 15 min. O pod se desliga sozinho. Teto: `max_usd 2`, `max_hours 3`. Custo em `runpod/runs/<slug>-<data>/summary.json`.

Sem `RUNPOD_API_KEY`, ou se o RunPod falhar, o `factory render` cai para `local-cpu` (`render.runpod.fallback_local: true`).

Detalhes da API, empacotamento e segurança do pod: `runpod/README.md`.
