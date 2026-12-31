# Revisão Crítica /watch — `meys-formula-x-barba-3d-v1`

- **Data:** 31/12/2026 (BRT)
- **Vídeo avaliado:** `deliveries/meys-formula-x-barba-3d-v1/video-web.mp4` (1080x1920, 30.0 fps CFR, 38,53 s, 4,41 MB)
- **Capa avaliada:** `deliveries/meys-formula-x-barba-3d-v1/cover.jpg` (1080x1920, 163,7 KB)
- **Referência viral:** https://www.tiktok.com/@curiio.lab/video/7709916207519927573 (432.100 views verificadas)
- **Frames inspecionados:** 20 frames (0,5 fps) cobrindo 100% da linha do tempo (00:00 a 00:38,5) via `skills/watch/scripts/watch_local.py`.

## Checklist Crítico (Bonequinhos Simples de Massinha — AGENTS.md 2.0.4)

1. **Elenco certo:** Sim — bonequinhos simples, lisos e arredondados de massinha via `char_clay_bonequinho_v1` (Léo e Caio), alternando com corte 3D explicativo do folículo (`prop_follicle_cutaway_v1`). Zero humanos realistas/stock/Rocketbox/Snow/Rain.
2. **Visual fiel aos originais:** Sim — massinha fosca, limpa, colorida e luz macia de estúdio no mesmo padrão de `corda-pular-3d-v1` e Kokeshi. Cabelo e barba não cobrem olhos nem boca.
3. **Movimento simples, suave e com propósito:** Sim — Léo pisca, vira a cabeça, gesticula de forma contida na dor, dá pulinho no payoff e acena abrindo o braço esquerdo para fora (sem atravessar a cabeça); Caio atua como ouvinte calmo com aceno discreto de cabeça. Sem tremor, sem congelamento, sem flutuação (grounding verificado em `z=0.0`).
4. **Ritmo, gancho e história original:** Sim — gancho imediato nos 2 primeiros segundos ("Por que a barba de uns caras cresce igual mata fechada e a sua parece um código de barras?"), linguagem brasileira natural, easter eggs sutis ("67" na camiseta do Léo e plaquinha "AURA" na bancada) e virada clara com explicação visual do folículo.
5. **Produto oficial em imagens reais:** Sim — o Meys Fórmula X aparece exclusivamente através de fotos oficiais originais recortadas da loja Meys (`meys-still-cutout.png` e `meys-ativos.jpg`) na cena 4 (a partir de 41,2% do vídeo), na cena 6 (CTA) e na capa dedicada. Zero modelagem 3D do produto, zero vídeo de terceiro, zero geração por IA.
6. **Áudio e legendas:** Narração `eleven_v4` (Will `CstacWqMhJQlnfLPxRG4`), sem risadas, silêncios limpos por `tools/clean-narration-audio.py`, SFX sincronizados nas transições e cama musical discreta (`tools/audio-qa.py` PASSOU). Legendas sincronizadas legíveis na zona segura.
7. **Capa dedicada:** `cover.jpg` (1080x1920, 163,7 KB) com enquadramento próprio no Blender, título "BARBA FALHADA? OLHA ISSO!" fora do rosto e dentro da zona segura 3:4/9:16, foto oficial real recortada do frasco sem poluição visual.
8. **Pontos honestos de melhoria para futuras iterações:** Na cena 2 (frame ~00:09), o pan para o Caio recorta parcialmente o ombro esquerdo do Léo; na cena 4, a base do recorte da garrafa passa bem próxima à borda frontal do anel ciano do pedestal. Nenhum dos dois compromete a clareza ou a retenção.

**VEREDITO: APROVADO**
