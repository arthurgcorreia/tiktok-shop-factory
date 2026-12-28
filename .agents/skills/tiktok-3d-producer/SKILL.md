---
name: tiktok-3d-producer
description: >-
  Use this skill to produce a complete end-to-end viral 3D TikTok Shop Brasil video using
  tiktok-shop-factory, from trending product research and reference video analysis through
  multi-voice ElevenLabs V4 narration, 3D v2 Blender scene direction, rendering, SFX v3
  mixing, dedicated 3D cover creation, QA validation, delivery to deliveries/<slug>/, and
  queue completion.
---

> **Desde 28/12/2026:** o padrão de produção é o **3D**, replicando a referência viral (`AGENTS.md` › 2.0). **Banimento permanente:** nada de bonecos 3D prontos/stock rigados (Grab3D `man-rigged.glb`, `human-muscles-rigged.glb`) nem do boneco procedural Python antigo (`lib/blender/character3d.py`) (`AGENTS.md` › 2.2). Referências: garimpo `python3 scripts/garimpo_videos_ia.py --out-dir /workspace/garimpo-ia --max-videos 20 --prefer-format 3d` (`AGENTS.md` › 2.3).

# Produtor Ponta a Ponta — Vídeo 3D TikTok Shop BR

Siga esta ordem exata (sem pular etapas). Consulte [viral_hooks_playbook.md](./references/viral_hooks_playbook.md) ao escrever o gancho e o roteiro.

## 1. Preparar worktree e fila
1. `git fetch origin` e crie um worktree isolado (`git worktree add .worktrees/producao-<slug> -b agente/producao/<slug> origin/main`). Nunca edite o checkout principal.
2. Leia `AGENTS.md`, `analytics/LEARNINGS.md`, `analytics/BASELINE.md` e `analytics/GANCHOS.md`.
3. Adicione/assuma o item na fila (`factory queue add` + `factory queue claim --worker <agente>`) e envie `heartbeat` periodicamente durante etapas longas.

## 2. Referência viral e pesquisa real
1. Rode `factory analyze "<link>" --slug <slug>` e `factory blueprint <slug>`. Preencha `contracts/reference-blueprint.json` cena a cena e inspecione `analysis/{analysis,transcript}.json` e `analysis/contact_*.jpg`. O vídeo replica essa construção.
2. Baixe foto real limpa do produto (sem selos de marketplace), recorte o fundo com método clássico (GrabCut/OpenCV, **zero IA generativa**) em `assets/cutout/` e inspecione visualmente.
3. Preencha `contracts/research.json` com fontes reais (`soldCount: null` se não houver fonte real verificada) e valide com `factory research <slug>`.

## 3. Roteiro viral multi-voz e hashtags
1. Alvo: 45–60 s (~135–160 palavras), ~18–22 shots (troca visual a cada 2–3 s), produto real em 65–85% (alvo ~74%).
2. Gancho 0–2 s inédito, engraçado, no padrão do que já deu certo e casado com o produto (sem frase fixa, sem repetir `analytics/GANCHOS.md`, sem `"Eu sei que você..."`).
3. Antes do áudio, preencha `narrationPlan` e `voiceSegments`: 1, 2 ou 3 vozes conforme a referência, quem fala cada linha, `voiceId`, emoção, entonação, pausas e ênfases. Will só quando a referência não pedir outro narrador. Texto falado concatenado = `voiceText`.
4. Confira volume real de cada hashtag (1 `#tiktokshopbrasil` + até 4 tags ≥ 50k posts, nunca < 15k, sem `#fyp/#viral/#foryou`):
   `python tools/check-hashtags.py --from work/<slug>/contracts/script.json --write`
5. Preencha `cover.notes`, `retentionFixes` (citando gancho/primeiro frame e personagem) e `checks`; valide com `factory script <slug>`.

## 4. Voz V4 e direção 3D v2
1. Gere o áudio: `factory voice <slug>` (usando `eleven_v4`; confira `voice.json`).
2. Gere timeline e esqueleto: `factory blender <slug>` (duração 45–60 s e `productRevealPct` 0.65–0.85).
3. Ative a skill `blender-3d-director` para modelar todos os shots `sNN()` + `s_cover()` com qualidade técnica alta. O visual segue o blueprint da referência, não um diorama fixo. `tapete-gelado-cachorro-3d-v1` é qualidade técnica, não molde. Desde 24/12/2026: nunca modele o produto em código nem mostre partes internas inexistentes dele; o produto aparece só pela foto original real (`AGENTS.md` › 2.1).
4. Valide com `factory blender <slug>` e `python tools/audit-3d-scene.py work/<slug>/blender/<slug_underscore>_3d.py`.
5. Teste frames (`--test`) nos shots-chave e em `s_cover:1`, inspecione visualmente e corrija antes do render completo.

## 5. Render, áudio v3, capa e QA
- **Onde renderizar:** Antigravity usa `--backend local-cpu` exclusivamente na própria nuvem (nunca RunPod). Grok Bot usa RunPod com GPU econômica (`--backend runpod`; desde 23/12/2026 RTX 3070 e outras baratas, Community Cloud primeiro pelo menor preço, fallback só 3090/3090 Ti), `local-cpu` só como fallback. Configuração fixa: **`720x1280`, `6` amostras, `OIDN`, `--existing skip`**.
- Rode `factory compose <slug>`, `factory sfx <slug>`, `factory mix <slug>`.
- Monte a **capa dedicada `cover.jpg`** (`1080x1920`, ≤ 300 KB) a partir de `s_cover` (nunca frame cru), título na área segura sem cobrir rosto, validada com `tools/validate-cover.py`.
- Rode `factory qa <slug>` até **exit 0** (ajustes de som em `contracts/sfx_adjust.json` se preciso). Valide `audio-qa.py critique` também no `video-web.mp4`.

## 6. Entrega (5 passos obrigatórios)
1. `factory deliver <slug>`.
2. Copie `work/<slug>/app/{video-web.mp4,cover.jpg,card.json}` + `deliverable.json` (e `timeline.json`/`scene-plan.json`) para `deliveries/<slug>/` (`video-web.mp4` ≤ 8 MB, `cover.jpg` ≤ 300 KB; nunca copie `video.mp4`). O `card.json` leva `referenceUrl` do vídeo de referência no TikTok e, se o som for reutilizado, `audioUrl`/`audioLabel`.
3. Registre o gancho em `analytics/GANCHOS.md` e `analytics/ganchos.json`.
4. Rode `tools/validate-delivery.py`, `scripts/run-guards.py` e os testes (`unittest`).
5. Commit + push na branch, merge na `main` + push (`.github/workflows/publish-app.yml` publica no app automaticamente), `factory queue done <id> --slug <slug>` e reporte hash do commit + caminho `deliveries/<slug>/`.
