# Brief: roteiro e plano de cenas (script.json)

Siga `AGENTS.md`, `contracts/reference-blueprint.json`, `analytics/LEARNINGS.md` e `analytics/GANCHOS.md`. O CLI acrescenta no fim a seção "O que a retenção mostrou". Replique a construção da referência: gancho, narrativa, cortes e tom. Não recicle o roteiro nem o visual de um vídeo nosso anterior. Sem frase fixa.

Antes de `factory voice`, preencha:
- `narrationPlan.voiceCount` = 1, 2 ou 3, conforme a referência
- `narrationPlan.cast[]` com speaker, voiceId, voiceName e why
- `narrationPlan.lines[]` com sceneId, speaker, voiceId, text, emotion, intonation, pauses, emphasis
- `narrationPlan.copyNotes` em pt-BR natural
- `voiceSegments[]` com os mesmos campos + `pauseAfterMs`
- `referenceReplication` dizendo o que foi copiado (hook, visualStyle, characters, sets, palette, framing, camera, cuts, transitions, captions, narrative, voices, sound)

Will (`CstacWqMhJQlnfLPxRG4`) só quando a referência não pedir outro narrador. Modelo `eleven_v4`. Vozes rejeitadas proibidas. Guia manual: `factory voice <slug> --guide`.

Shots: siga os cortes da referência. `startWord` = palavras da fala onde o corte acontece. Produto só em foto ou vídeo original real.
`editFormat`: `reference` (padrão), `drop-aura` (desfecho no drop / farmando aura) ou `surprise-reveal`. Edição de alto nível adaptável: `AGENTS.md` › 2.4 — nunca crave clipe ou template fixo.
Se o som for reutilizado do TikTok, copie `audioUrl` / `audioLabel` do research.
Hashtags: no máximo 5 — exatamente uma `#tiktokshopbrasil` e tags ≥ 50 mil posts (nunca < 15 mil), nunca `#fyp/#viral/#foryou`. Confira com `tools/check-hashtags.py --from contracts/script.json --write`.
Preencha `checks.followsReferenceConstruction` e `cover.notes`. Troque `status` para `ready` e rode `factory script <slug>`.

**Exceção Aura Drop (`drop-aura`):** somente o phonk famoso, sem efeitos sonoros, narração ou voz; cortes e efeitos visuais nas batidas; um único texto central adaptado ao público do produto. Use `tools/aura-drop-edit.py`. Veja `AGENTS.md` › 2.5. Esta instrução de SFX continua valendo para os outros formatos.
No roteiro de Aura Drop, registre essa frase em `centeredText` e deixe `voiceText`, `voiceSegments` e `spokenCta` vazios.

## Regra 2.0.7
A CTA do roteiro usa cta.delivery = "grito_desesperado" e e falada por um personagem gritando, mais alto, assustado ou desesperado, nunca pelo narrador calmo. Sem risada.
