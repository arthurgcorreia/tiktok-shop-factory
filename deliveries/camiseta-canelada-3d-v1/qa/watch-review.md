# Revisão crítica /watch — camiseta-canelada-3d-v1

- **Arquivo revisado:** `work/camiseta-canelada-3d-v1/app/video-web.mp4` (49,03 s, 1080x1920, 30 fps, 7,12 MB)
- **Método:** `skills/watch/scripts/watch_local.py` a 1 fps (49 frames + transcrição faster-whisper alinhada), contact sheet completo, tiras de movimento dos planos re-renderizados (s01, s02, s03, s06, 6 quadros cada), quadros dos planos de produto e capa.
- **Correção feita nesta revisão:** a narração diz que o Caio chegou "com a roupa de lavar o quintal" e que "aquela blusa velha era tão larga que dava pra abrigar o casal da chuva", mas ele aparecia com a mesma camiseta laranja ajustada. Os planos "antes" (s01, s02, s03 e s06, até "o Caio foi se trocar rapidinho") e a capa foram refeitos com a blusa velha, larga e desbotada cinza (novo componente reutilizável `roupa_blusa_velha_larga_v1`). Só s01, s02, s03 e s06 foram re-renderizados no RunPod; a narração e a trilha do `video-web.mp4` são exatamente as mesmas (áudio copiado bit a bit do vídeo anterior).

## Checklist
1. **História e sentido geral:** gancho no primeiro segundo ("Três anos de namoro, e o Caio quase estragou a foto por causa da roupa!"). Agora o visual acompanha a narração: antes, blusa velha larga e desbotada; explicação do contorno amplo x próximo; presente; produto em foto oficial; Bia aprova a foto e solta a piada da camiseta branca "à noite"; CTA com pergunta. Começo, meio e fim coerentes.
2. **Zero flutuação / grounding:** pés de Bia e Caio apoiados no tapete em todos os planos com personagens. `check-3d-acting-and-grounding.py`: 11 cenas aprovadas.
3. **Atuação natural e contida:** bonequinhos com gestos curtos (abrir braços, olhar de lado, acenar) e volta ao repouso, respiração leve, piscadas. Nenhum personagem congelado o plano inteiro, sem tremor, sem braços atravessando corpo ou cabeça. As mangas folgadas da blusa nova acompanham os ombros sem atravessar o tronco.
4. **Beleza e distinção:** Bia (pele clara, cabelo longo preto, vestido rosa) e Caio (pele negra, cabelo cacheado) são claramente distintos e no estilo de massinha dos vídeos campeões.
5. **Produto só em fotos oficiais:** s07 (par preto e branco), s08 (branca + tabela de medidas), s09/s10 (fotos oficiais na sala) e a capa usam apenas recortes/fotos oficiais do anúncio (assets/product/sources.json, TikTok Shop PDP 1732113041469900792). Nenhum produto modelado, nenhum vídeo de terceiros.
6. **Áudio, legendas e cenário:** transcrição completa do gancho ao CTA, sem palavras cortadas e sem risadas. `audio-qa.py` PASSOU (0 falhas). Legendas brancas com contorno preto e palavra ativa em amarelo, na parte de baixo, sem cobrir rostos; nos planos de produto ficam abaixo dos quadros das fotos. Cenário limpo, sem partículas soltas.
7. **Metadados:** `card.json` com legenda, 5 hashtags verificadas (`check-hashtags.py` PASSOU) e `referenceUrl` do TikTok.
8. **Elenco certo:** bonequinhos simples de massinha (`char_clay_bonequinho_v1`), sem rigs realistas.
9. **Movimento simples e suave** e **ritmo:** planos alternam casal, diorama de contorno e vitrines do produto.
10. **Visual:** massinha limpa e colorida, luz macia, cenário de sala decorada.

## Pontos fracos restantes
- Os planos duram de 4 a 5,6 s, mais longos que os 2–3 s ideais.
- A blusa velha é larga e desbotada, mas tem cara de caixa; as mangas são curtas e meio soltas do tronco.
- Nos planos finais só a Bia aparece; o Caio com a camiseta nova não é mostrado (a camiseta aparece só na foto oficial, o que respeita a regra do produto).
- Caio continua de bermuda verde e tênis, então "roupa de lavar o quintal" aparece só pela blusa.

**VEREDITO: APROVADO**
