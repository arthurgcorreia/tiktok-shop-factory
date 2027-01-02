# Revisão crítica /watch — kit-dermachem-acido-salicilico-3d-v2

Revisão do vídeo final de 46,53 s (1080x1920, 30 fps), usando a extração local do /watch: 47 quadros, um por segundo, do início ao fim, além das prévias de movimento anteriores ao render. A primeira transcrição automática do mix omitiu o trecho de 9 a 30 s; a transcrição por plano da voz confirmou que toda a narração está presente e corresponde ao roteiro.

## Plano a plano
- **s01 (0–4,77 s):** Gui se inclina para dar o beijo de boa noite e recua assustado; Júlia reage surpresa. O gancho aparece desde o primeiro quadro. Câmera: zoom_punch.
- **s02 (4,77–8,73 s):** a testa de Júlia fica com reflexos claros enquanto a luminária acende mais. Câmera: tilt_reveal.
- **s03 (8,73–12,90 s):** Júlia passa o guardanapo na testa, o brilho some e volta. Câmera: orbit_subtle.
- **s04 (12,90–17,30 s):** Júlia cutuca o pontinho escuro ao lado do nariz; ele permanece, e Gui observa. Câmera: focus_rack.
- **s05 (17,30–21,77 s):** corte 3D do poro, com oleosidade e pele morta formando um tampão. Câmera: slow_push_in.
- **s06 (21,77–25,73 s):** linhas de ar passam sobre o tampão e sua ponta escurece, virando o cravo. Câmera: pan_truck.
- **s07 (25,73–29,73 s):** o calendário muda para terça-feira e Gui mostra a foto oficial do kit Dermachem. Câmera: dolly_out_reveal.
- **s08 (29,73–35,07 s):** foto oficial e os quatro passos em rótulos sincronizados: sabonete, esfoliante, sérum secativo e gel hidratante. Câmera: tilt_reveal.
- **s09 (35,07–40,60 s):** dias depois, Júlia manda um beijinho representado por um coração, e Gui põe a mão no peito. Câmera: handheld_drift.
- **s10 (40,60–46,53 s):** Gui grita assustado, com a boca sincronizada à fala, ergue as mãos e depois aponta para baixo; a foto oficial continua inteira ao lado. Câmera: whip_transition.

## Critérios
- **Animação esquelética:** Gui e Júlia usam char_clay_bonequinho_v1 com armature. As dez cenas passaram em tools/check-3d-acting-and-grounding.py. Gestos contidos e com intenção, olhar variável e pés apoiados; não foi observado personagem congelado ou tremor.
- **Personagens:** Gui usa boné azul, barba e camiseta verde-água; Júlia é morena, de cabelo longo preto e vestido coral.
- **Variedade:** cada plano mostra uma ação diferente e a câmera se movimenta em todos; tilt_reveal só reaparece depois de vários planos.
- **Produto:** somente foto oficial do anúncio TikTok Shop 1732260043594237335, a partir de 25,73 s.
- **Áudio e legendas:** narração ElevenLabs eleven_v4 sem risadas; CTA gritada e mais alta; 42 efeitos sonoros e música lofi. Análise de áudio aprovada. Legendas legíveis na parte superior, sem cobrir os rostos.
- **Correções:** antes do render foram ajustados o cabelo e o brilho da testa, as posições das mãos, o trajeto do coração, os enquadramentos e os rótulos. Depois do primeiro render, s01 foi renderizado novamente porque os braços internos dos personagens se cruzavam, e s10 porque a foto do produto ficava cortada na borda. A mixagem foi ajustada até a análise de áudio passar sem falhas.

## Limitações
Há bastante espaço livre acima dos personagens e abaixo, principalmente nos planos abertos, e os planos duram mais que os 2–3 segundos recomendados. Ao levantar o guardanapo em s03, ele passa brevemente diante de um olho. Em s07 e s09, os braços internos do casal ficam próximos e se sobrepõem em alguns quadros. A transcrição também registrou pequenas variações de pronúncia ("um beijinho", "pegar" em vez de "pega ar", "serossecativo"), sem impedir a compreensão.

VEREDITO: APROVADO
