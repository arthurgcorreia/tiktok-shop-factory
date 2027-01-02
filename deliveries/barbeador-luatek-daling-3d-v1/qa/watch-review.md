# Revisão crítica /watch — barbeador-luatek-daling-3d-v1

Revisão do vídeo final de 47,27 s (1080x1920, 30 fps), com 47 quadros extraídos pelo /watch ao longo de todo o vídeo, comparados à transcrição, além das prévias de movimento e dos quadros de frente e 3/4.

## Plano a plano
- **s01 (0–4,67 s):** Tiago e Bia posam para a foto; Bia segura o celular, estranha a barba e abaixa o aparelho. O gancho aparece desde o primeiro quadro. Câmera: zoom_punch.
- **s02 (4,67–9 s):** Tiago vira o rosto e mostra um lado liso e o outro com barba volumosa. Câmera: orbit_subtle.
- **s03 (9–13,73 s):** Tiago olha o relógio e passa a lâmina descartável pelo rosto. Câmera: tilt_reveal.
- **s04 (13,73–18,37 s):** Tiago coça a região irritada sob o queixo e depois esconde o rosto atrás do buquê; Bia observa discretamente. Câmera: pan_truck.
- **s05 (18,37–23,57 s):** corte da pele; a lâmina descartável passa sobre a pele, deixa vermelhidão e alguns pelos compridos. Câmera: slow_push_in.
- **s06 (23,57–27,57 s):** Bia apresenta a foto oficial do Luatek Daling. Câmera: dolly_out_reveal.
- **s07 (27,57–32,4 s):** foto oficial e três legendas explicam aparador de barba, barbeador de tela e aparador de nariz. Câmera: handheld_drift.
- **s08 (32,4–35,47 s):** indicador de bateria enche ao lado da foto oficial com o cabo conectado. Câmera: focus_rack.
- **s09 (35,47–41,07 s):** Tiago, com a barba alinhada, faz pose; Bia se aproxima e levanta o celular. Câmera: whip_transition.
- **s10 (41,07–47,27 s):** Bia grita assustada, com olhos e boca abertos, ergue os braços e aponta para baixo; o produto continua visível. A voz da CTA é mais alta que a narração. Câmera: pan_truck em sentido inverso.

## Critérios
- **Animação esquelética:** Tiago e Bia usam char_clay_bonequinho_v1 com armature de 21 ossos. As dez cenas passaram em tools/check-3d-acting-and-grounding.py. Movimentos suaves, com intenção, olhar variável e pés apoiados; não há personagens congelados nem tremor visível.
- **Personagens:** Tiago, moreno de cabelo cacheado e camiseta amarela, diferencia-se claramente de Bia, de pele clara, coque e moletom roxo.
- **Variedade:** cada plano tem ações próprias e nove tipos de movimento de câmera; o pan_truck só volta no último plano, invertido.
- **Produto:** somente fotos oficiais do anúncio do Luatek Daling DL-9006, sem sobrepor os rostos.
- **Áudio e legendas:** narração ElevenLabs eleven_v4 sem risadas, transcrição completa correspondente ao roteiro, 38 efeitos sonoros e música. Legendas legíveis na parte superior, sem cobrir rostos.
- **Correções:** antes do render foram ajustados enquadramentos, a posição da lâmina perto do olho, o tamanho da boca no grito e a visibilidade da irritação. Depois, a versão web foi reexportada em 1080x1920 e os efeitos sonoros foram ajustados. Vídeo master, vídeo web e áudio passaram com zero falhas.

## Limitações
Os planos abertos têm bastante espaço acima e abaixo dos personagens, e alguns planos são mais longos que os 2–3 segundos recomendados. Em s02, um cotovelo se aproxima da borda do quadro, e em parte do s10 a mão de Bia chega perto do fundo da vitrine do produto. Nada disso impede a compreensão da história ou a leitura do produto.

VEREDITO: APROVADO
