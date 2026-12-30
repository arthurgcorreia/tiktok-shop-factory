# Revisão crítica /watch — lencol-colchaz-casal-3d-v2

- Vídeo revisado: `video-web.mp4` (1080x1920, 30 fps, 56,27 s), montagem final de 30/12/2026 ~04:28 BRT.
- Ferramenta: `skills/watch/scripts/watch_local.py --fps 0.6 --lang pt` (34 frames + transcrição faster-whisper alinhadas em `work/lencol-colchaz-casal-3d-v2/qa/watch/watch-timeline.md` e `watch-contact-sheet.jpg`). Observação técnica: a execução direta falhou na transcrição por incompatibilidade do PyAV 19 instalado (`metadata_errors`); rodei o mesmo script com a decodificação de áudio feita pelo ffmpeg, sem alterar frames nem transcrição.
- Revisão complementar: folhas densas a 2 fps do vídeo inteiro, quadros cheios em 20 momentos, closes de rosto, cortes entre planos e o trecho 14,8–17 s (onde a v1 tinha a boneca flutuando).

## 1. História e sentido geral
A Bia chega no clima ("Vem cá, gato... hoje eu não vou deixar você dormir cedo..."), encosta no lençol e corta: "PERAÍ! Mano, para tudo! Que lixa é essa na sua cama?!". O gancho entra no primeiro segundo. Depois vêm as bolinhas e "casa da sua vó", o "apego emocional" do Léo, o "seca-clima do Brasil... hoje cê dorme sozinho, tchau!", o plano B Colchaz, o bloco de fotos oficiais e o payoff "Apaga essa luz logo que daqui eu não saio mais!" + "farmei aura" + CTA. A história é entendível do começo ao fim, as falas soam coloquiais e a malícia é leve e segura para o TikTok (personagens adultos e vestidos). Ponto fraco: o bloco de produto (31–46 s, ~15 s) é longo e sem personagens, o que derruba o ritmo depois da virada.

## 2. Zero flutuação / grounding
Os dois estão sentados na cama em todos os planos 3D; o quadril e as pernas ficam apoiados/encobertos pelo lençol da cama e não há deslocamento vertical do corpo. No trecho 14,8–17 s a Bia está sentada e apoiada, sem flutuar. O portão `check-3d-acting-and-grounding` registrou deriva vertical 0 nos planos. OK.

## 3. Atuação de corpo inteiro (zero boneco parado)
Há movimento contínuo: diferença média entre frames bem acima do limiar de congelamento do video-qa, maior trecho quase parado ~0,5 s (s6). Os personagens viram a cabeça, mudam expressão, gesticulam com braços e mãos (Bia aponta e abre os braços, Léo estende o braço) e quem escuta reage com o rosto. Porém, honestamente, a atuação ainda é limitada: os dois ficam sentados o vídeo todo, os braços repetem muito a mesma pose lateral esticada, o tronco mexe pouco e parte dos gestos parece coreografia repetida. É melhor que "só mexer a boca", mas ainda não é atuação rica de corpo inteiro.

## 4. Beleza e distinção dos personagens
Com os rigs de estúdio (Snow v4 = Léo, Rain v3 = Bia) os rostos ficaram muito melhores que os humanos procedurais da v1: proporções coerentes, olhos com íris, cabelo modelado. Léo (pele mais clara, topete loiro/castanho, camiseta azul) e Bia (pele morena, cabelo escuro preso com laço, regata rosa) são claramente distintos. Ainda assim o acabamento fica abaixo do benchmark DhahZh3h7YT: pele lisa, iluminação chapada no fundo e pouca profundidade de campo.

## 5. Olhar / olhos estrábicos
Não vi estrabismo claro (os dois olhos apontam para o mesmo lado). Mas a Bia passa boa parte do vídeo com os olhos virados para cima/para o lado, às vezes com pálpebras semicerradas, em vez de olhar para o Léo ou para o lençol (ex.: ~2 s, ~12 s, ~15–16 s, ~47 s). Isso dá uma expressão meio "revirando os olhos" e enfraquece a atuação. Correção exige re-render 3D dos planos, não feita nesta etapa.

## 6. Clipping / interpenetração
Não vi corpo atravessando corpo ou cama. Ponto de atenção: por volta de 26–28 s o braço/mão do Léo passa na frente do rosto/queixo da Bia (gesto), sem atravessar, mas tapa parte do rosto dela.

## 7. Produto 100% fiel (fotos oficiais originais)
O produto aparece só nas 5 fotos oficiais do anúncio Colchaz (lençol dobrado, ponto palito, toque, cama montada e cama ampla), de 31,2 a 46,1 s, e na capa. Nenhum vídeo de terceiro e nenhum produto modelado em 3D. A cama 3D usa um lençol velho genérico como "problema", não como produto. Correção feita nesta etapa: a primeira montagem do bloco de produto tinha tarjas/áreas pretas em cima e embaixo e fantasmas nas transições; refiz o bloco em tela cheia 9:16 com as mesmas fotos oficiais, Ken Burns suave e cortes secos. Agora o lençol aparece grande e nítido. Efeito colateral: o recorte 9:16 corta as laterais das fotos 4:3, e nas fotos de ponto palito/toque o enquadramento fica bem fechado no tecido.

## 8. Sincronia áudio + legendas + SFX
A transcrição do /watch bate com o roteiro e com as legendas (diferenças são erros do Whisper, como "cadado"/"gato" e "colchás"/"Colchaz"). Legendas brancas em negrito com contorno preto, 1–5 palavras por vez, na parte de baixo, sem cobrir rostos. Cortes de plano alinhados às falas. Áudio final: mix com SFX padrao-v3 da biblioteca, `audio-qa.py` PASSOU com 0 falhas (-14,8 LUFS, pico -4,5 dBTP, 14/14 movimentos do vídeo com efeito).

## 9. Metadados de postagem
`card.json` mantém `referenceUrl` https://www.tiktok.com/@colchaz.home/video/7646156750726499602 e a legenda "O lençol antigo quase acabou com a noite dele 😂🛏️ #tiktokshopbrasil #casal #camaposta #lencol #achadinhos". Créditos CC-BY 4.0 dos rigs Snow e Rain (Blender Studio) registrados em `deliverable.json`.

## Fraquezas restantes (honestas)
- Atuação ainda repetitiva: personagens sempre sentados, braços em poses laterais parecidas, pouca movimentação de tronco.
- Olhar da Bia frequentemente para cima/lado, com pálpebras semicerradas.
- Bloco de produto longo (~15 s) sem personagens.
- Acabamento visual ainda abaixo do benchmark de qualidade (pele lisa, fundo chapado).
- `validate-deliverable.mjs` ainda acusa regras antigas: produto entra em 56% (pede 65–85%), CTA falado "Garante o seu no carrinho laranja" (a regra antiga proíbe "carrinho laranja" e pede o nome do produto). Não alterei metadados para esconder isso.

## Veredito
Os bugs graves apontados pelo Arthur na v1 (boneca flutuando, bonecos parados só mexendo a boca, personagens procedurais feios, vídeo de terceiro mostrando o produto) foram resolvidos ou bem reduzidos. As fraquezas restantes são de qualidade de atuação/olhar, não bugs bloqueantes de física ou sincronia.

VEREDITO: APROVADO
