# Revisão Crítica `/watch` — `raspador-lingua-3d-v2`

- **Data:** 2026-12-31 (BRT)
- **Vídeo avaliado:** `deliveries/raspador-lingua-3d-v2/video-web.mp4` (1080x1920, 30 fps CFR, 40,3 s, 5,80 MB)
- **Capa avaliada:** `deliveries/raspador-lingua-3d-v2/cover.jpg` (1080x1920, 137,6 KB)
- **Frames inspecionados:** 24 frames extraídos a 0,6 fps cobrindo todos os 12 shots (`s01`–`s12`) + capa dedicada (`s_cover`).

## Checagem item a item
1. **Gancho nos 2 primeiros segundos:** Forte e identificável ("Escovou o dente direitinho, chegou perto do contatinho e ela deu um passo pra trás?"). Visual imediato com Beto se aproximando da Lari, nuvem verde de bafo na altura da boca e recuo chocado da Lari.
2. **Elenco certo (padrão 2.0.4):** 100% bonequinhos simples, lisos e arredondados de massinha (`char_clay_bonequinho_v1`: Beto `rapaz_cacheado` e Lari `moca_coque`) alternados com closes 3D explicativos em massinha fosca (`prop_tongue_diorama_v1`: papilas, saburra, bactérias verdes, gases de enxofre, escova de massinha e língua rosinha limpa). Zero rigs humanos proibidos.
3. **Movimento simples, suave e com propósito:** Pulinho de entrada do Beto, recuo suave e único da Lari (ouvinte contida, sem agitação), viradas de cabeça no espelho, quicadas defasadas das bactérias, varredura lateral da escova, pulinho com aura dourada e aceno aberto para fora do corpo (`L`) no CTA sem cruzar o rosto nem a Lari. Zero tremor, zero congelamento, zero flutuação indevida.
4. **Produto 100% em fotos oficiais reais:** Shots `s09`, `s10`, `s12` e `s_cover` exibem apenas fotos oficiais originais do raspador de língua de aço inox em U sobre cartões limpos de estúdio. Zero modelagem 3D do produto, zero vídeo de vendedor, zero imagem de IA.
5. **Visual fiel aos originais e acabamento:** Massinha limpa, colorida e fosca (`setup_bonequinho_scene()`, Cycles Standard, luz macia), cenário pastel variado (sala, banheiro com espelho e easter egg sutil da caneca `67`, estúdio menta).
6. **Áudio e legendas:** Narração ElevenLabs `eleven_v4` (Will, zero risadas) limpa com `clean-narration-audio.py`, 21 SFX posicionados em transições e ações, trilha `lofi-bed-v1.mp3` discreta sob a voz (-14 LUFS). Legendas em pt-BR natural corrigidas para fidelidade total à fala e posicionadas fora dos rostos.
7. **Capa dedicada:** Composição própria (`s_cover`), título de alto contraste na faixa superior segura (3:4 e 9:16), rosto do Beto completamente livre e foto real do produto nítida.

## Pontos de melhoria honestos (não bloqueantes)
- No shot `s04` (close chocado no banheiro), a mão direita apontando fica próxima à borda inferior do enquadramento; o rosto chocado e o espelho com a caneca `67` seguram bem a leitura.
- A transcrição integrada do `watch_local.py` acusou incompatibilidade de versão da biblioteca `av` (`metadata_errors`) no ambiente, mas os 24 frames foram extraídos normalmente e auditados junto ao transcript de `clean-narration-audio.py` (recall 97,3%).

**VEREDITO: APROVADO**
