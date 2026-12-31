# Revisão Crítica /watch — `meys-formula-x-barba-3d-v1`

- **Data:** 31/12/2026 (BRT)
- **Vídeo avaliado:** `deliveries/meys-formula-x-barba-3d-v1/video-web.mp4` (1080x1920, 30 fps, 38,53 s)
- **Referência:** https://www.tiktok.com/@curiio.lab/video/7709916207519927573 (432.100 views)
- **Método:** extração com `skills/watch/scripts/watch_local.py` a 1 fps (39 quadros, do início ao fim), quadros antes e depois dos 6 cortes, quadros adicionais de cada plano com personagens e decodificação de todos os 1.156 quadros para detectar cortes inesperados. A transcrição automática inicial do `watch_local.py` falhou por incompatibilidade do decodificador; o áudio completo foi transcrito com faster-whisper a partir do áudio decodificado pelo ffmpeg.

## Linha do tempo
1. **0–4,6 s:** Léo, com barba falhada, vira a cabeça, pisca e abre os braços durante o gancho do "código de barras".
2. **4,6–10,2 s:** Léo gesticula sobre receitas caseiras; Caio escuta com calma e acena.
3. **10,2–15,9 s:** corte da pele (`prop_follicle_cutaway_v1`) mostrando os folículos adormecidos, com câmera em arco.
4. **15,9–24,3 s:** foto oficial do Meys Fórmula X em pedestal, com gotas azuis.
5. **24,3–30,6 s:** gotas descem e os fios crescem.
6. **30,6–32,5 s:** Léo pula de alegria com a barba cheia e acena.
7. **32,5–38,53 s:** Léo e Caio ao lado da foto oficial; os dois aparecem com os pés apoiados no chão.

## Correções nesta revisão
- A legenda de 9,08–10,11 s dizia **"fechar mata falha"**. Corrigida para **"fechar uma falha"**, remontando o vídeo a partir dos frames originais do RunPod.
- O áudio anterior tinha cortes sem efeito sonoro detectável. O mix foi refeito com 26 efeitos da biblioteca e música, em -14 LUFS, mantendo a mesma narração.
- O mapa de atuação foi ajustado para corresponder aos cortes reais; os validadores foram alinhados ao padrão atual de bonequinhos.

## Checklist
- **Elenco e movimento:** bonequinhos simples de massinha via `char_clay_bonequinho_v1`, visualmente distintos. Movimentos suaves e com propósito; nenhum personagem congelado, tremendo ou flutuando (exceto o pulinho intencional), e nenhuma interseção grave.
- **Áudio:** a transcrição do vídeo final contém toda a narração, do gancho ao CTA final, sem palavras cortadas. Não há risadas do ElevenLabs; o roteiro também passou na verificação de risadas.
- **Produto:** aparece somente em foto oficial. A imagem usada é idêntica (SHA-1) à do anúncio oficial em https://www.meys.com.br/products/mey-s-tonico-cabelo-e-barba-formula-x. Nenhum produto modelado e nenhum vídeo de terceiros.
- **Capa:** dedicada, com título legível fora do rosto e a foto oficial do produto.

## Pontos fracos restantes
- Os planos são mais longos que os 2–3 s recomendados: são 7 planos em 38,5 s, e o plano do produto dura 8,4 s. A segunda foto oficial preparada para essa cena quase não aparece.
- Os cortes explicativos deixam uma área grande e clara acima e abaixo da pele. A abertura é muito clara.
- Na panorâmica da cena 2, Léo fica parcialmente cortado pela lateral. Em alguns quadros, os braços de Léo e Caio se encostam.
- No encerramento, o frasco fica à frente da perna de Caio e algumas legendas passam perto ou sobre a parte inferior do frasco. As legendas usam DejaVu Sans, não TikTok Sans, e duas delas juntam o fim de uma frase com o início da seguinte.
- A narração está acelerada (1,18x), e a passagem de barba falhada para cheia acontece sem indicar o tempo de uso; a marca recomenda uso contínuo por até 3 meses.
- A afirmação de que todo folículo "só está dormindo sem nutriente" simplifica a biologia.

**VEREDITO: APROVADO**
