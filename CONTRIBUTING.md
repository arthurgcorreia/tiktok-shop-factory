# Como contribuir

## Regra rígida de versionamento
1. **Toda implementação nova só está entregue quando está no GitHub**: commit com mensagem descritiva em pt-BR + `git push origin main`. Trabalho que ficou só local não conta.
2. Mensagem de commit: primeira linha curta no imperativo dizendo **o quê** (ex.: `render: retoma blocos parciais no backend local-gpu`); corpo dizendo **por quê** e como testar.
3. Um commit por mudança lógica. Nada de "update", "fix" ou "wip" soltos.
4. Antes de commitar, rode:
   ```bash
   python -m unittest discover -s tests
   python -m unittest discover -s runpod/tests
   python scripts/secret_scan.py          # falha se achar chave/token
   python scripts/sync_agent_docs.py --check
   ```
5. Nunca commitar: `.env`, chaves (ElevenLabs, RunPod, Vercel, TikTok), `work/`, `.venv/`, `.tools/`, frames, vídeos baixados ou renders. O `.gitignore` já cobre; não force (`git add -f`) nada disso.
6. Regras de produto/estilo mudaram? Edite **só** o `AGENTS.md` e rode `python scripts/sync_agent_docs.py` (atualiza `CLAUDE.md`, `GEMINI.md` e `.cursor/rules/`).
7. Vídeo novo aprovado que vira referência: copie para `examples/<slug>/` só os arquivos pequenos (script de cenas, `timeline.json`, `deliverable.json`, `audio/sfx_timeline.json`, transcrição, `research/sources.txt`). Nunca frames ou mp4.

## Fluxo de branch
- `main` é a verdade. Mudança grande: branch `feat/<assunto>`, PR para `main`, merge depois dos testes.
- Dois orquestradores ao mesmo tempo (Grok Bot e Gemini): cada um trabalha em `work/<slug>` próprio (pego pela fila) e só commita código/docs, nunca `work/`.
