# Skills de Edição de Vídeo com Efeitos (Padrão do Projeto)

Curadoria técnica feita em 29/12/2026 (pedido do Arthur) com foco em edição profissional de vídeos curtos verticais (9:16), color grading forte, efeitos sincronizados na batida (*beat sync*) e tipografia limpa no estilo nativo do TikTok.

> **Regra do repositório:** o único arquivo padrão de regras continua sendo o `AGENTS.md` na raiz. Nenhum arquivo paralelo (`CLAUDE.md`, `GEMINI.md`, `AGENTS.md` interno) é mantido nesta pasta.

## Skills avaliadas e decisão

| Repositório | Estrelas | Último push | Licença | Decisão | Motivo |
|---|---:|---|---|---|---|
| [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) | 116.025 | 2026-12-29 | Apache-2.0 | **Adotada (plugin/CLI)** | Motor HTML-para-vídeo já integrado na fábrica para motion graphics e overlays de alta precisão. |
| [kajisho5/ffmpeg-skill](https://github.com/kajisho5/ffmpeg-skill) | 19.075 | 2026-12-29 | MIT | **Adotada (referência + CLI pinado)** | Principal skill FFmpeg para agentes: traduz intenção em grafo de filtros único e valida o arquivo de saída automaticamente. |
| [n0an/ffmpeg-skill](https://github.com/n0an/ffmpeg-skill) | 26 | 2026-11-29 | MIT | **Adotada (vendored em `ffmpeg-recipes/`)** | Receitas categorizadas em Markdown puro (edição avançada, áudio, encoding, overlays) sem dependências extras. |
| [ZiadAbdelkarim/beat-synced-edit](https://github.com/ZiadAbdelkarim/beat-synced-edit) | 24 | 2026-08-08 | MIT | **Adotada (vendored em `beat-synced-edit/`)** | Mapeamento real de batidas, energia e *flash montage* em Python (`librosa` + FFmpeg) para cortes exatos no drop. |
| [AEON-7/aeon-music-video](https://github.com/AEON-7/aeon-music-video) | 8 | 2026-11-13 | MIT | **Adotada (vendored em `aeon-music-video/`)** | Compositor áudio-reativo (`librosa` RMS/onset/beat) que dirige cadeias FFmpeg de *bloom*, aberração cromática, *exposure flash* e *hard cuts*. |
| [AskEditor/ai-video-editing-skills](https://github.com/AskEditor/ai-video-editing-skills) | 26 | 2026-10-28 | MIT | **Referência pinada** | 41 efeitos modulares (`grade`, `glitch`, `punch-in`, `freeze-point`, `captions`) úteis como catálogo complementar. |
| [remotion-dev/skills](https://github.com/remotion-dev/skills) | 10.546 | 2026-12-28 | Sem SPDX padrão | **Avaliada (opcional)** | Excelente para motion graphics em React, mas pesada (Node/Chromium) frente ao stack FFmpeg + `librosa` para edits Aura Drop. |
| [unclejobs-ai/motion-video-skill](https://github.com/unclejobs-ai/motion-video-skill) | 198 | 2026-11-17 | MIT | **Avaliada (opcional)** | Boa referência de stage gates para motion 15–90 s, mas focada em Remotion. |
| [Maybaah/tiktok-edit-skill](https://github.com/Maybaah/tiktok-edit-skill) | 0 | 2026-11-21 | MIT | **Rejeitada** | Sem comunidade/adoção (0 estrelas); coberta com folga por `beat-synced-edit` + `aeon-music-video`. |

Os hashes exatos de commit de cada repositório avaliado e adotado estão pinados em `skills/video-editing/pinned.json`.

## Uso no pipeline Aura Drop

1. **Detecção de batidas e drop:** `skills/video-editing/beat-synced-edit/beat_map.py` e `tools/aura-drop-edit.py` (usando `librosa` + `scipy`).
2. **Filtros CC, flashes, tremor e aberração cromática no drop:** cadeias FFmpeg baseadas em `skills/video-editing/aeon-music-video/scripts/dmt_flash_editor.py` e `skills/video-editing/ffmpeg-recipes/references/advanced-editing.md`.
3. **Instalação opcional do CLI `kajisho5/ffmpeg-skill`** (para tarefas avulsas via agente):
   ```bash
   cargo install --git https://github.com/kajisho5/ffmpeg-skill --rev a0b5294b21bf
   ```
4. **Fonte padrão TikTok Classic:** `assets/fonts/TikTokSans/TikTokSans-Bold.ttf` (oficial `tiktok/TikTokSans`, licença SIL OFL 1.1).
