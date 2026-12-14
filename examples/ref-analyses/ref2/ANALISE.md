# Referência viral 3D nº 2: @curiio.lab, "raspador de língua" (67 s, 5,5 M views, 100,4 mil likes)
URL: https://vt.tiktok.com/ZSGAstmFB/ (id 7711044858890259733, postado em 22/11/2026, 433 comentários, 5.212 reposts) | arquivo: `/workspace/ref-3d/ref2/ref.mp4` (HEVC 1080x1920 30 fps) | metadados: `ref.info.json`
Análise feita no áudio separado com demucs (voz / sem-voz) + fluxo óptico do vídeo (Farneback). Scripts e dados brutos nesta pasta (`analysis_*.py`, `sfx_segments.json`, `sfx_stats.json`, `motion.json`, `motion_events.json`, `event_map_raw.json`).
Os rótulos dos eventos visuais da tabela abaixo foram conferidos à mão em contact sheets (3 quadros por efeito); os tempos e níveis são medidos.

## 1. Em uma frase
Explicador 3D "mito vs. mecanismo" (o culpado do mau hálito não está no estômago, está na saburra da língua), com **câmera sempre em movimento e um efeito sonoro para a maioria dos movimentos — principalmente risers longos de 1–3 s com dezenas de ticks dentro —, sem música**, só voz alta e comprimida + efeitos.

## 2. Números-chave (SFX)
| medida | valor |
|---|---|
| sons distintos (segmentos acima de -36 dB no stem sem-voz) | **38 em 67 s = 0,57 por segundo** |
| contando cada tick dentro de trens/risers (inícios de onset, ≥ 70 ms entre si) | **234 = 3,5 por segundo** |
| por janela de 10 s (0–10, 10–20 … 60–67): sons distintos | **10 · 3 · 1 · 11 · 4 · 6 · 3** (máx. em qualquer janela de 10 s: 12) |
| por janela de 10 s: com ticks | 27 · 6 · 2 · 52 · 57 · 66 · 24 (máx. 75) |
| espaçamento entre inícios de sons distintos | mínimo 0,17 s · p10 0,19 s · mediana 1,33 s · 9 pares < 0,25 s |
| espaçamento entre ticks de um trem | mínimo 0,07 s · mediana 0,09 s |
| tempo do vídeo com algum efeito tocando | 23,2 s = **35%** |
| música de fundo | **nenhuma** (piso do stem sem-voz = -54,5 dB entre efeitos) |
| loudness integrada voz / sem-voz | -13,7 LUFS / -22,4 LUFS (**sem-voz = voz − 8,7 dB**) |
| nível por duração (RMS do efeito ativo vs. RMS da voz em fala, voz = -14,9 dBFS) | curtos (<0,3 s): **-20 dB** (n=19) · médios (0,3–1 s): **-10,6 dB** (n=11) · longos (≥1 s): **-9,3 dB** (n=8) |
| pico de 12 ms do efeito vs. RMS da voz | longos: mediana -4,3 dB; curtos (ticks): mediana -13,7 dB; o mais forte (riser 34,3 s) -1,3 dB |
| efeitos em cima de fala | 37 de 38 (o efeito toca por baixo da voz, nunca num buraco) |

## 3. Mapa evento visual → SFX (os 38 sons, na ordem do vídeo)
| # | t (s) | dur (s) | evento visual | classe do evento | som (classe) | pico vs voz (dB) | sub-ticks |
|---|---|---|---|---|---|---|---|
| 0 | 0.72 | 0.12 | escovada 1 (vai e volta do pincel nos dentes) | golpe repetido (stroke) | tick/ping tonal curto | -13 | 1 |
| 1 | 0.90 | 0.09 | escovada 2 | stroke | tick/ping tonal curto | -14 | 1 |
| 2 | 1.07 | 0.09 | escovada 3 | stroke | tick/ping tonal curto | -12 | 1 |
| 3 | 1.41 | 0.10 | escovada 4 | stroke | tick/ping tonal curto | -12 | 1 |
| 4 | 1.58 | 0.10 | escovada 5 | stroke | tick/ping tonal curto | -14 | 1 |
| 5 | 1.75 | 0.98 | zoom-in no pincel + espuma/partículas ("todo dia") | zoom_in + particles | trem de ticks / varredura | -5 | 10 |
| 6 | 2.94 | 0.09 | pincel sai de quadro / câmera recua | slide_out / zoom_out leve | tick/ping tonal curto | -18 | 1 |
| 7 | 4.06 | 0.29 | nuvens amarelas de cheiro brotam ("bafo da manhã") | particles / grow | pop/ping médio | -18 | 3 |
| 8 | 5.62 | 0.09 | câmera avança na língua, bactéria verde pula na cena ("Sabe por quê?") | zoom_in + impact | thump/impacto grave | +0 | 1 |
| 9 | 8.33 | 0.81 | contador em anel sobe 75→90% (8 passos) | counter (trem de ticks) | trem de ticks / varredura | -5 | 8 |
| 10 | 12.27 | 0.51 | ícone ✗ vermelho + estômago surgem ("como muita gente pensa") | appear + impact | whoosh/sweep | +0 | 2 |
| 11 | 14.23 | 0.05 | câmera chega na língua (corte 13,0 s) | zoom_in → impact curto | tick/ping tonal curto | -7 | 1 |
| 12 | 19.76 | 0.21 | migalhas marrons ("células") brotam | appear / particles | pop/ping médio | -6 | 3 |
| 13 | 29.86 | 0.54 | nuvem de enxofre + câmera recua para visão geral (corte 29,97 s) | zoom_out + transition | trem de ticks / varredura | -9 | 6 |
| 14 | 31.18 | 0.35 | escova entra deslizando por cima | slide_in | whoosh/sweep | -6 | 4 |
| 15 | 32.87 | 0.10 | escovada na língua 1 | stroke | tick/ping tonal curto | -17 | 1 |
| 16 | 33.10 | 0.12 | escovada 2 | stroke | tick/ping tonal curto | -15 | 1 |
| 17 | 33.30 | 0.14 | escovada 3 | stroke | tick/ping tonal curto | -18 | 1 |
| 18 | 33.58 | 0.12 | escovada 4 | stroke | tick/ping tonal curto | -15 | 1 |
| 19 | 33.82 | 0.11 | escovada 5 | stroke | tick/ping tonal curto | -16 | 1 |
| 20 | 34.06 | 0.12 | escovada 6 | stroke | tick/ping tonal curto | -12 | 1 |
| 21 | 34.27 | 1.77 | whip-zoom-out + corte 34,4 s p/ cena do raspador ("Finalmente") | zoom_out + transition (riser) | riser/crescendo (pico em 0.8 s) | -1 | 15 |
| 22 | 36.44 | 1.33 | raspador desce do topo ("raspador de língua") | slide_in (riser) | riser/crescendo (pico em 0.5 s) | -5 | 14 |
| 23 | 38.70 | 0.04 | raspador pousa na língua | impact | tick/ping tonal curto | -3 | 1 |
| 24 | 39.38 | 3.33 | raspador arrasta a saburra, bactérias saltam ("puxa a saburra pra frente") | loop + stroke (arrasto contínuo) | riser/crescendo (pico em 0.7 s) | -4 | 40 |
| 25 | 43.97 | 0.74 | cena do gráfico: barra do raspador cresce −10→−75% | grow | swell grave subindo (riser) | -1 | 8 |
| 26 | 44.91 | 0.67 | barra chega a −75% + gases saem | counter + particles | trem de ticks / varredura | -3 | 7 |
| 27 | 47.89 | 0.26 | 2ª barra (escova) cresce −30→−45% | grow | pop/ping médio | -6 | 4 |
| 28 | 49.02 | 0.82 | corte p/ papilas ("tem bônus") + partículas brilhantes | transition + particles | trem de ticks / varredura | -4 | 7 |
| 29 | 50.88 | 0.16 | papilas trocam (limpas) | appear | pop/ping médio | -15 | 2 |
| 30 | 52.02 | 0.91 | câmera avança entre as papilas ("ficam livres") | camera_move / zoom_in | trem de ticks / varredura | -7 | 11 |
| 31 | 53.58 | 1.97 | queijo + tomate surgem com explosão de partículas ("comida aparece mais") | appear + particles (21 pops) | trem de ticks / varredura | -2 | 21 |
| 32 | 55.74 | 0.35 | raspador faz a passada + câmera recua | stroke + zoom_out | whoosh/sweep | -8 | 5 |
| 33 | 57.08 | 1.47 | corte p/ pia: água enxágua o raspador ("enxágua e pronto") | transition + loop (água) | riser/crescendo (pico em 0.8 s) | -4 | 16 |
| 34 | 58.91 | 1.41 | corte 58,9 s + relógio "10 segundos" cresce e gira | transition + grow + rotate/counter | riser/crescendo (pico em 0.6 s) | -3 | 15 |
| 35 | 61.72 | 1.30 | carrinho rola/cresce na tela + folhas ("toca no carrinho") | slide_in + grow + particles | riser/crescendo (pico em 0.6 s) | -4 | 14 |
| 36 | 63.24 | 0.53 | carrinho assenta | impact | trem de ticks / varredura | -10 | 6 |
| 37 | 64.78 | 1.07 | cartão final "RASPADOR DE LÍNGUA" surge (sem voz) | appear (text) + riser | whoosh/sweep | — | 2 |

### Classes de evento observadas (todas viraram tipo no v3)
- **golpe repetido** (escovadas, passadas do raspador): 1 tick tonal curto (~90–120 ms, centroide 4–5,5 kHz) por golpe, 0,17–0,25 s entre eles, sem nenhum som entre os golpes.
- **câmera / zoom-in**: sobe junto — riser ou whoosh de avanço; **zoom-out / whip**: whoosh que começa no fim do giro e cresce durante o push-in seguinte (pico 0,5–0,8 s depois do início; é o som mais alto do vídeo, 34,3 s).
- **corte de cena**: só 3 dos 10 cortes têm som próprio (29,97 · 34,40 · 58,90) — todos com o som começando **0,11 s antes** (−0,11 / −0,12 / +0,01 s). Os outros 7 cortes são secos (a voz e o movimento de câmera carregam).
- **aparecer / pop-up de ícone** (✗, estômago, relógio, barras, comida, carrinho): pop/ping tonal médio (0,2–0,5 s) ou impacto grave (centroide ~1 kHz, +0 dB vs. voz).
- **cresce / scale-up** (barras do gráfico, relógio, carrinho): swell grave subindo (centroide 900 Hz, pendente +1,5) e depois **trem de ticks** (contador sobe 75→90%; barras −10→−75%).
- **partículas** (cheiro, migalhas, gases, folhas, comida): clusters de pings/pops curtos (7–21 por cluster).
- **ação contínua** (raspador arrastando, água): textura longa de 1,5–3,3 s com 14–40 ticks.
- **entrada/saída** (escova entra, raspador desce, carrinho rola): sweep/riser curto de 0,35–1,3 s.

## 4. Alinhamento som × movimento
- No **início** do movimento, nunca depois do pico. Todos os 55 movimentos que o `motion-scan` detecta (10 cortes, 17 zoom-in, 15 zoom-out, 12 aparições, 1 câmera): quando há som, a mediana do atraso (início do som − início do movimento) é **zoom_in −0,017 s · zoom_out −0,003 s · corte +0,010 s · aparição +0,013 s**, ou seja, ±1 frame (0,033 s). Nos cortes o som vem ~3 frames antes (−0,11/−0,12 s).
- Para sons longos o início é o do movimento e o **pico vem depois** (atack 0,5–0,8 s nos 6 risers de 1,3–3,3 s: 34,3 · 36,4 · 39,4 · 57,1 · 58,9 · 61,7 s): o som "sobe" enquanto o objeto/câmera termina o movimento.
- Os trens (contador, golpes) têm 1 tick por passo discreto do movimento, não por tempo.

## 5. O que a referência NÃO faz (importante — honestidade)
Dos 55 movimentos detectados, só **12 (22%)** têm um som distinto começando entre −0,20 s e +0,10 s do início do movimento (56% se contar tiques dentro de risers/trens; só **3 de 10 cortes**). A referência é **seletiva, alta e longa**: a 1ª metade (0–29 s) é esparsa (13 sons, com pausas de 5,5 s e 9,9 s entre eles), a 2ª metade (29–67 s) é muito mais densa. A sensação de "som em todo zoom / crescimento" vem da densidade dos risers com ticks na 2ª metade. O nosso padrão v3 (um som por evento, sempre) é **mais estrito que a referência** por pedido do Arthur.

## 6. Gancho, ritmo e o que fez funcionar
- **Gancho (0–2 s)**: não é "Como funciona X": é paradoxo cotidiano — "Você escova os dentes todo dia." com a escova 3D batendo nos dentes e **5 ticks sincronizados com cada escovada** (0,72 · 0,90 · 1,07 · 1,41 · 1,58 s), seguido de um zoom-in com espuma (1,75 s). O som já entrega "satisfying" antes de a explicação começar.
- **Pergunta aos 5,6 s** ("Sabe por quê?") com impacto grave na câmera avançando na língua → **fato numérico aos 8,3 s** (anel contando até 90% com 8 ticks) → **mito desmentido aos 12,3 s** (✗ no estômago) → mecanismo em corte transversal/papilas → "bônus".
- **Prova por gráfico** (43,9–48 s): barras raspador −75% vs. escova −45% (grow + ticks), em vez de depoimento/vendas. O 3D mostra o número crescendo.
- **Ritmo visual**: câmera nunca para (17 zoom-in, 15 zoom-out, 10 cortes em 67 s = 1 mudança forte a cada ~1,5 s); legenda 1–2 palavras; um ícone/objeto novo a cada 2–3 s.
- **Produto/CTA só no final**: ferramenta aparece em 34 s ("Finalmente"), "10 segundos" (relógio, 58,9 s), carrinho 3D rolando em 61,7 s e cartão de título aos 64,8 s com riser sem voz (o carrinho **laranja** da fala NÃO deve ser copiado — regra nossa: sem "carrinho laranja"/cor no CTA).
- **Áudio**: voz masculina de narração ElevenLabs-like, rápida e comprimida (-13,7 LUFS), **sem trilha**; sem silêncio entre frases (maior pausa 0,24 s); efeitos por baixo da voz.

## 7. Novo vs. `/workspace/ref-3d/ANALISE.md` (@dicasdaloli, adesivo de espinha)
| | ref 1 (@dicasdaloli) | ref 2 (@curiio.lab) |
|---|---|---|
| som de efeitos | quase inaudível no stem sem-voz (picos -36…-40 dBFS vs. voz -28 dB RMS; ~3 sons acima de -36 dB), sem música; pops de ícone discretos | **sound design pesado**: 38 sons distintos / 234 ticks, 35% do tempo com efeito, sem-voz = voz −8,7 dB |
| voz | 193 palavras/min (6,8 síl/s), -25 LUFS (baixa), 60 s | 165 palavras/min (5,5 síl/s), **-13,7 LUFS (alta, comprimida)**, 67 s |
| gancho | "Como funcionam os adesivos de espinha?" + rosto 3D estranho | paradoxo "você escova os dentes todo dia e mesmo assim…" + escova com tick por escovada |
| mito | "não existe raiz" / espremer é ruim | "o culpado não mora no estômago, como muita gente pensa" |
| prova | selo "+11 mil vendidos" + mão real com produto | **gráfico 3D** de barras (−75% vs. −45%) + "10 segundos"; produto em 3D (não recorte real) |
| câmera | zoom/pan lineares suaves | whip-zoom, push-in e corte em todo lugar; sons de câmera |
| duração | 60 s | 67 s (acima dos 45–60 s do nosso formato) |
O que muda para nós: (1) **densidade e tipos de som** (SFX v3); (2) som como **riser/swell que sobe junto do movimento**, não só pop curto; (3) **trem de ticks** para tudo que conta/repete; (4) **prova numérica animada** como alternativa ao selo de vendidos (sem substituir o selo + recorte real do formato); (5) mix mais alto da voz/efeitos que o ref 1.

## 8. Comparação com as nossas regras (SFX v2) e com o papa-bolinhas-3d-v2
- v2: ≥ 0,25 s entre efeitos e ≤ 6 por 10 s. A referência tem **9 pares de sons a < 0,25 s** (mín. 0,17 s) e janelas com **10 e 11** sons distintos (2 de 7 janelas acima de 6), ou até 75 contando os ticks.
- `papa-bolinhas-3d-v2/audio/sfx_timeline.json`: 62 eventos (cortes + pops de pílula + squish/whir/reveal…), sem nenhum evento de zoom, crescimento, slide, giro ou contador. Com as regras v2 o `sfx-place` **descarta 34 dos 62 (55%)**, ficando com 28 cues; com o v3 (mesmos eventos) ficam 60 e só 2 são duplicatas; o plano v3 acusa erro por não ter `visualEvents` (precisa listar os movimentos de câmera/escala).
- Níveis: v2 usava cut/popup -14 dB; a referência mostra whoosh/riser/impacto a ~-10 dB e ticks bem mais baixos (-18/-20 dB) → novos níveis do v3 (ver `SFX_STANDARD.md`).

## 9. Narrador (voz) — para casar uma voz ElevenLabs
Não consigo "ouvir"; as características abaixo são **medidas no stem de voz** (demucs) + transcrição; idade, sotaque e "estilo" são inferência.
| | ref 2 (@curiio.lab) | ref 1 (@dicasdaloli) |
|---|---|---|
| gênero / idade (inferido) | masculino, adulto jovem (~25–35) | masculino, adulto jovem (~25–35) |
| tom (F0, medido com yin; inclui um pouco de ruído de frames sem voz) | **mediana ~150 Hz**, p25 123 – p75 182 Hz, moda 110–150 Hz, ênfases até ~215 Hz (p90) → barítono/tenor médio, entonação viva (±4–5 semitons) | **mediana ~156 Hz**, p25 132 – p75 178 Hz, moda 130–170 Hz → mesmo registro, entonação mais contida |
| energia | alta, "voz de reels/explicador", muito comprimida (-13,7 LUFS integrado) | média; gravada baixa (-25 LUFS, RMS -28 dBFS) |
| ritmo | 165 palavras/min (5,5 sílabas/s), pausas ≤ 0,24 s (cortadas rente) | **193 palavras/min (6,8 sílabas/s)**, pausas ≤ 0,24 s |
| brilho | centroide médio ~1,05 kHz (voz cheia, grave-médio) | centroide ~1,05 kHz (idem) |
| sotaque (inferido) | português do Brasil neutro, sem sotaque regional marcante | idem |
| tipo ElevenLabs a procurar | "narrador social/explicador", masculino jovem, PT-BR, energético, rápido, claro, sem "voz de locutor grave" | idem, ainda mais rápido (ajustar `speed` ~1.1–1.2) |
Trechos limpos (só voz, demucs, fade 15 ms, normalizados a -20 LUFS, pico ≤ -4 dB): **`/workspace/ref-3d/ref2/voice_excerpt.wav`** (0–12,8 s, "Você escova os dentes todo dia… como muita gente pensa.") e **`/workspace/ref-3d/voice_excerpt_ref1.wav`** (0–14,9 s, "Como funcionam os adesivos de espinha… você para de mexer…"). São áudios de terceiros: usar **só para escolher/casar uma voz da biblioteca ElevenLabs por ouvido**, não para clonar a voz de uma pessoa real sem autorização.

## 10. O que mudou no pipeline por causa desta análise
`SFX_STANDARD.md` (seção SFX v3 — densidade), `tools/sfx-place.py` (tipos novos, `visualEvents`, auto-cues, trens de ticks, loop, `--motion-events`, perfil padrao-v3), `tools/motion-scan.py` (novo), `tools/audio-qa.py` (cobertura no plano e no vídeo, trecho sem efeito, densidade v3), `tools/validate-deliverable.mjs` (padrao-v3 obrigatório no 3D, plano/cobertura/densidade/relatório), `PRE_RENDER_CHECKLIST.md`, `FORMATO_3D_PADRAO.md`, `AGENTS.md`, 16 sons novos CC0 em `sound-library/`. Teste ponta a ponta: `/workspace/tiktok-shop-pipeline/qa-tests/sfx-v3/run.sh`.
