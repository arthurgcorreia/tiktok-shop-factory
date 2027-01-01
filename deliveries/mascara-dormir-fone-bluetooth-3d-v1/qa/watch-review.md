# Revisão Crítica /watch — mascara-dormir-fone-bluetooth-3d-v1

- **Data:** 01/01/2027 (BRT)
- **Vídeo avaliado:** video-web.mp4, 1080x1920, 30 fps, 54,37 s.
- **Referência:** https://www.tiktok.com/@05gate/video/7722171819683335444
- **Método:** revisão do vídeo inteiro com `skills/watch/scripts/watch_local.py`, 33 quadros distribuídos do início ao fim, antes e depois da correção, além de quadros intermediários de todos os planos, quadros antes e depois dos cortes e a capa. Transcrições do /watch comparadas com as do audio-qa no mix e na voz isolada.

## Linha do tempo
1. **0–5,0 s:** Dudu aparece no primeiro quadro, as cortinas abrem e ele abre os braços e acena.
2. **5,0–10,9 s:** Dudu e Clara juntos; ela aparece cansada.
3. **10,9–17,1 s:** Clara começa com um travesseiro sobre a cabeça; ele desliza e cai na cama. Ela abre os braços, frustrada, e olha para Dudu.
4. **17,1–23,7 s:** diorama explicativo genérico da luz atravessando parte da pálpebra e do som chegando ao ouvido.
5. **23,7–31,0 s:** Dudu abre os braços para pedir desculpas; Clara gesticula uma pausa para o carinho.
6. **31,0–37,0 s:** revelação da máscara em duas fotos oficiais; Clara aponta para o produto.
7. **37,0–42,7 s:** foto oficial do tecido, com 95% de algodão.
8. **42,7–49,1 s:** Clara se balança relaxada e Dudu acena; aparecem estrelas de aura.
9. **49,1–54,37 s:** fotos oficiais, seta para baixo e pergunta final.

## Correções
- **Travesseiro (10,9–12,2 s):** começava suspenso no ar atrás da Clara. A cena 3 foi renderizada novamente: ele começa apoiado na cabeça dela, desliza e cai sobre a cama, mantendo os mesmos tempos dos efeitos sonoros.
- **Capa:** a linha "ANO NOVO," passava da borda superior da faixa roxa. O título foi centralizado dentro da faixa.

## Checklist
1. **História:** o gancho das sete da manhã no Ano Novo apresenta o conflito imediatamente. A história é compreensível e termina com o casal reconciliado e a pergunta para comentários; o humor vem do "carinho só depois de dormir" e da aura recuperada.
2. **Grounding:** pés dos personagens apoiados no chão, com sombras de contato. Nenhum personagem flutuando.
3. **Atuação:** gestos contidos, com entrada e saída suaves e retorno ao repouso; o outro personagem reage discretamente com olhar, piscar e cabeça. Sem tremor ou movimentos frenéticos. Não foram observados membros atravessando o corpo.
4. **Personagens:** Clara, de coque e roupa roxa, e Dudu, de boné amarelo, barba e camiseta verde, são distintos e agradáveis.
5. **Produto:** somente fotos oficiais do anúncio exato, conferidas com os arquivos de origem, em quadros e pedestais. Nenhum produto modelado e nenhum vídeo de terceiros.
6. **Áudio e legendas:** a transcrição do audio-qa final contém toda a narração, de "Sete da manhã do ano novo" até "Você acorda cedo ou dorme até tarde?", com WER de 3,6%. A última passagem do /watch com o modelo base gerou uma transcrição incompleta e incorreta, mas o fluxo de áudio é idêntico ao da versão anterior, cujas transcrições estavam completas. Sem palavras cortadas e sem risadas do ElevenLabs. Legendas brancas com contorno escuro e destaque amarelo, na parte inferior; todas as 65 legendas ficam dentro do quadro e não cobrem rostos nem o produto.
7. **Metadados:** `card.json` contém legenda com cinco hashtags verificadas e o `referenceUrl` correto.
8. **Elenco:** bonequinhos simples de massinha, com cores foscas e luz macia.

## Pontos fracos restantes
- Nove planos em 54 segundos, mais longos que os 2–3 s recomendados; vários planos repetem o mesmo enquadramento frontal do casal. Há bastante parede vazia no terço superior.
- No desfecho, a narração fala da playlist da Clara e do café do Dudu, mas a imagem só mostra os dois em pé, sorrindo e gesticulando. O abraço de Dudu é apenas uma abertura de braços.
- O travesseiro cai sozinho, sem que Clara o segure, e depois fica parcialmente escondido atrás dela.
- A legenda "CONTINUA CAPTANDO SONS" (21,4 s) é a mais larga: continua inteira, mas chega perto das laterais. Algumas legendas passam sobre os sapatos em planos mais próximos.
- Na capa, duas estrelas laterais tocam levemente a área branca da foto do produto, e a moldura fica logo acima da cabeça da Clara, sem cobrir rostos.
- O audio-qa manteve um aviso: o efeito de batida em 12,2 s não foi confirmado por correlação no mix; o resultado geral passou.

**VEREDITO: APROVADO**
