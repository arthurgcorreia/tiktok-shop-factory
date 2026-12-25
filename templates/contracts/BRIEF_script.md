# Brief: roteiro e plano de cenas (script.json)

Siga `AGENTS.md`, `docs/FORMATO_3D_PADRAO.md`, `analytics/LEARNINGS.md` e `analytics/GANCHOS.md`. O CLI acrescenta no fim a seção "O que a retenção mostrou". Nas notas (`checks` e `retentionFixes`) diga como o primeiro frame deste vídeo cuida do gancho, que é o momento fraco nº 1 do catálogo, seguindo o padrão do que já deu certo e a referência deste vídeo, sem frase fixa. Não repita ganchos que já estão no registro `analytics/GANCHOS.md`. Copie o que converteu na referência (gancho, ritmo, estrutura), adaptado ao formato 3D. Sem referência, o vídeo original segue o mesmo padrão em 3D.

Estrutura da fala (~140–170 palavras ≈ 45–60 s com Will V4):
Gancho no padrão do que já deu certo e da referência do vídeo (o vídeo que viralizou, `corda-pular-3d-v1`, é informativo e de curiosidade e abre com "Como funciona uma corda de pular com rolamento?"), muito forte e engraçado, quanto menos parecer anúncio melhor, sem frase fixa → **personagem identificável vivendo a dor** ("Se o teu braço é fininho assim... e até o pote de palmito te vence") → de onde vem o problema → o mecanismo (corte transversal) → resultado satisfatório → "Mas ...? Não!" (mito) → jeito errado → "Só um detalhe: ..." (dica) → "Esse aqui é o <produto>, mais de X mil vendidos" (só com número real) → como usar → "tá com um preço bom, toca em <produto> aqui embaixo" → "E aí, ...?" (pergunta que volta para a dor do personagem).
O personagem volta resolvido perto do CTA (shot `character`).

Boas práticas do V4 na `voiceText`: `[curious]` no gancho, `[excited]` na virada, `[surprised]` no satisfatório, `[short pause]` para respiro; pontuação dita o ritmo; números por extenso ("mil quatrocentos e cinquenta watts").
Elenco multi-voz (desde 22/12/2026): se houver mais de 1 personagem falando no roteiro, preencha também `voiceSegments` (com o texto falado idêntico ao `voiceText`), mantendo Will (`CstacWqMhJQlnfLPxRG4`) como narrador e escolhendo vozes secundárias curadas em `factory voices` (`tsf/voices.py`; nunca vozes rejeitadas). Para gerar manualmente na web, use `factory voice <slug> --guide`.

Shots: um a cada 2–3 s (~18–24). `startWord` = palavras exatas da fala onde o corte acontece. O shot `product` (foto real) tem que cair perto de 75% do vídeo.
Pílulas de 1–3 palavras em cada ideia; a pílula do `cartCta` entra no CTA e fica até o fim.
Hashtags na `caption`: no máximo 5 — exatamente uma `#tiktokshopbrasil` e as outras grandes e ativas do nicho, com ≥ 50 mil posts (nunca < 15 mil), nunca `#fyp/#viral/#foryou`. Confira o volume real de cada tag no TikTok (`tools/check-hashtags.py --from contracts/script.json --write`, endpoint `stats.videoCount`) e preencha `hashtagCounts`.
Preencha `checks` dizendo onde cada item do checklist acontece. Troque `status` para `ready` e rode `factory script <slug>`, depois `factory voice <slug>`.
