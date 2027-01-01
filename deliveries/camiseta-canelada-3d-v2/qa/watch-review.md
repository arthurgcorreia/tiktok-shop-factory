# Revisão Crítica /watch — camiseta-canelada-3d-v2

- **Arquivo revisado:** `work/camiseta-canelada-3d-v2/app/video-web.mp4` (49,03 s, 1080×1920, 30 fps, 7,48 MB)
- **Contact sheet:** `/workspace/slot2v2-sheet.jpg` (29 frames a 0,6 fps + transcrição completa)
- **Data:** 01/01/2027 (BRT)

## Checklist obrigatório
1. **História e sentido geral:** Aprovado. Gancho imediato nos 2 primeiros segundos ("Três anos de namoro, e o Caio quase estragou a foto por causa da roupa!"), virada clara explicando caimento amplo vs. próximo e fechamento com o Caio já vestido com a camiseta justa escura ao lado da Bia e a piada leve da Bia pegando a branca à noite.
2. **Zero flutuação / grounding:** Aprovado. `tools/check-3d-acting-and-grounding.py` aprovou 11/11 cenas `.blend`; pés da Bia e do Caio e bases das vitrines firmemente apoiados no chão em todos os planos.
3. **Atuação natural, contida e fiel ao `acting-map.json`:** Aprovado. Quem conduz cada momento gesticula com propósito e volta ao repouso; ouvinte reage de forma contida (olhar de lado, sobrancelha, inclinação sutil), sem tremor ou agitação constante.
4. **Beleza e distinção dos personagens:** Aprovado. Bia (vestido coral, cabelo longo preto) e Caio (cabelo cacheado, antes com blusa velha larga cinza desbotada com remendo/manchas; depois com camiseta justa escura) são muito distintos e expressivos.
5. **Produto 100% fiel (fotos oficiais originais):** Aprovado. O produto aparece exclusivamente em fotos oficiais originais recortadas/emolduradas (`cutout_pair.png`, `cutout_white.png`, `official_07.jpg` com tabela de medidas), sem modelagem 3D do produto nem vídeo de terceiro.
6. **Áudio limpo + legendas + cenário limpo:** Aprovado. `tools/audio-qa.py` aprovado com 0 falhas (65/65 cues, 36/36 eventos de movimento com SFX, -14,8 LUFS, pico verdadeiro <= -1,0 dBTP, 0 clipping), sem risadas do ElevenLabs, legendas brancas com contorno preto sincronizadas e fora de rostos e do produto.
7. **Veredito explícito:** **VEREDITO: APROVADO**
8. **Metadados de postagem:** Aprovado. `card.json` preserva `referenceUrl` válido (`https://www.tiktok.com/@gabi.angelless/video/7711418966794718471`) e legenda limpa com 5 hashtags verificadas.
9. **Elenco certo (30/12/2026 15:21 BRT):** Aprovado. Bonequinhos simples de massinha (`char_clay_bonequinho_v1`), sem rigs humanos realistas/aposentados.
10. **Movimento simples, suave e com propósito:** Aprovado. Easing suave, gestos contidos, ninguém congelado.
11. **Ritmo e explicação:** Aprovado. 20 cortes de câmera de ~2,1–2,8 s alternando casal, closes explicativos de silhueta e vitrines oficiais do produto.
12. **Fidelidade ao mapa de atuação v2.0 e benchmark técnico:** Aprovado. `tools/validate-acting-map.py` aprovado (incluindo `beats[].camera` obrigatório), iluminação macia e contraste limpo.
13. **Visual fiel aos originais:** Aprovado. Massinha limpa, colorida e macia com easter eggs sutis (`67` e `FARMAR AURA`) integrados à decoração da sala.
14. **Câmera sempre viva (regra permanente 01/01/2027 16:00 BRT):** Aprovado. Nenhum plano tem câmera parada/travada. Todo beat executa o efeito planejado em `acting-map.json` via `anim_camera_moves_v1` (`zoom_punch`, `pan_truck`, `focus_rack`, `slow_push_in`, `orbit_subtle`, `whip_transition`, `dolly_out_reveal`, `tilt_reveal`, `handheld_drift`), confirmado visualmente no contact sheet e por `motion-scan.py` (36 eventos detectados incluindo `zoom_in` e `zoom_out`).

## Pontos fracos honestos (não bloqueantes)
- Na primeira metade de `s09` (38,3–40,9 s), ao focar mais perto no Caio com a camiseta justa nova, a borda superior do quadro da foto oficial branca acima dele fica levemente cortada no topo (a foto completa aparece inteira na segunda metade de `s09` e em `s10`).
- Nos closes individuais de `s01`–`s03`, parte do rosto/braço do outro bonequinho aparece na borda lateral do quadro 9:16 (aceitável em cena de diálogo lado a lado, porém um pouco justo).

**VEREDITO: APROVADO**
