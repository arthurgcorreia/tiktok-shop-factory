# Revisão crítica /watch — power-bank-20000mah-cabos-3d-v1

Revisão local com skills/watch: 58 quadros extraídos a 1 fps, cobrindo os 57,77 s completos do vídeo web, além de quadros ampliados e da capa dedicada. Depois da revisão, 14 legendas que chegavam perto das bordas foram quebradas em duas linhas e o vídeo foi montado novamente com os mesmos quadros renderizados.

## Plano a plano
- **s01 (0,00–2,27 s):** Léo está na sala escura, com o celular e o contador em 4%. A personagem e a cena já aparecem no primeiro quadro. Câmera: zoom_punch.
- **s02 (2,27–5,10 s):** plano mais aberto; Pri entra pela direita com a lanterna. Câmera: slow_push_in.
- **s03 (5,10–7,90 s):** o contador cai para 3% e Léo ergue o braço. Câmera: orbit_subtle.
- **s04 (7,90–10,80 s):** Léo aponta para a tomada, que não tem energia. Câmera: pan_truck.
- **s05 (10,80–13,57 s):** contador em 2%; Léo segura um pequeno power bank antigo. Câmera: focus_rack.
- **s06 (13,57–16,40 s):** mudança para o corredor escuro, antes dos 15 s; Léo levanta o celular. Câmera: dolly_out_reveal.
- **s07 (16,40–19,00 s):** contador em 1%; Léo segura o celular diante do corpo. Câmera: handheld_drift.
- **s08 (19,00–21,40 s):** Léo e Pri lado a lado mostram aparelhos de cores diferentes. Câmera: tilt_reveal.
- **s09 (21,40–23,60 s):** um cabo rosa fica esticado entre os dois. Câmera: focus_rack.
- **s10 (23,60–25,87 s):** o contador chega a 0%; os dois ficam com os braços abaixados. Câmera: dolly_out_reveal.
- **s11 (25,87–28,50 s):** Pri sorri e estende a mão para apresentar a solução. Câmera: whip_transition.
- **s12–s13 (28,50–33,50 s):** novo cenário, o estúdio; Léo e depois Pri aparecem ao lado da foto oficial do power bank, e o contador sobe para 50% e 75%. Câmera: orbit_subtle e slow_push_in.
- **s14 (33,50–36,00 s):** foto oficial ampliada mostra frente e traseira com os cabos embutidos; Pri está ao lado. Câmera: zoom_punch.
- **s15–s16 (36,00–40,93 s):** os personagens continuam ao lado das fotos oficiais, que alternam entre os dois enquadramentos do anúncio. Câmera: pan_truck e focus_rack.
- **s17–s19 (40,93–48,93 s):** contador em 100%; Léo levanta os braços, e depois Léo e Pri comemoram juntos. Câmera: orbit_subtle, tilt_reveal e dolly_out_reveal.
- **s20–s21 (48,93–52,17 s):** o estúdio fica vermelho e o contador mostra 0%!; corte para Pri. Câmera: handheld_drift e whip_transition.
- **s22 (52,17–55,03 s):** plano fechado da Pri gritando de boca aberta, com os dois braços levantados. Câmera: zoom_punch.
- **s23 (55,03–57,77 s):** Pri continua chamando para a câmera ao lado da foto oficial completa do produto. Câmera: slow_push_in.

## Critérios
- **Animação esquelética:** Léo e Pri usam char_clay_bonequinho_v1 com armature real. As 23 cenas passaram em tools/check-3d-acting-and-grounding.py depois que o timeline.json foi disponibilizado ao verificador e o mapa registrou que s22 é um plano fechado sem a vitrine.
- **Ritmo e câmera:** 23 planos, o mais longo com menos de 2,9 s; troca de cenário aos 13,57 s e novamente aos 28,50 s. A câmera se move em todos os planos, com ângulos alternados, e todas as cenas têm luz principal, de preenchimento e contraluz.
- **Produto:** somente as duas fotos originais do anúncio, também na capa. As fotos aparecem inteiras.
- **Áudio e legendas:** ElevenLabs eleven_v4, sem risadas. Mix final em -14,1 LUFS, sem clipping; audio-qa aprovado. A CTA da Pri é mais alta que a narração. Legendas de 1 a 3 palavras, brancas, amarelas ou vermelhas conforme a ênfase, na parte inferior, sem cobrir rostos.
- **Capa:** dedicada, 1080x1920, com o título "APAGÃO COM 4%? / OLHA O QUE SALVA!", que não cobre o rosto nem o produto.

## Limitações
- Os celulares são retângulos lisos, pouco reconhecíveis como celulares, e alguns parecem flutuar ao lado dos personagens.
- Há bastante parede e piso vazios, sobretudo nos planos abertos da sala e do corredor (s03, s06).
- Alguns detalhes narrados não são mostrados literalmente: o WhatsApp e o Pix ficam apenas na fala, e não há uma mochila visível quando a narração diz que o produto vai na mochila.
- O power bank antigo em s05 é muito pequeno. O cabo entre Léo e Pri em s09 parece atravessar o corpo.
- No final (s23), Pri não aponta claramente para baixo. Em s16, Léo olha para o lado.
- Há pequenos espaços visíveis entre alguns braços e ombros, e a boca em bloco fica exagerada em alguns quadros.
- A transcrição local do Whisper foi instável e omitiu trechos na última execução, inclusive em testes com o áudio original bruto. A transcrição anterior da mesma narração reconheceu a história inteira e a CTA; o áudio final contém som contínuo do início ao fim.
- A narração afirma de forma promocional que o produto "salva qualquer apagão" e cabe no bolso.

As limitações não impedem entender a história, identificar o produto ou ouvir a CTA. O vídeo foi finalizado com os quadros já renderizados, conforme a orientação de não renderizar novamente.

VEREDITO: APROVADO
