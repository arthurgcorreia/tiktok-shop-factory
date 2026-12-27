# Capa dedicada (`cover.jpg`)

A capa é a primeira coisa que a pessoa vê no app e no perfil. Ela é **construída de propósito**, não é um frame cru do vídeo com texto jogado por cima.

## Obrigatório
- Arquivo `cover.jpg`, **1080x1920** (9:16), até **300 KB**.
- Composição própria: assunto grande, fundo limpo, alto contraste.
- Área segura 9:16: texto e produto longe das bordas (TikTok corta topo, base e laterais).
- Título curto, legível, sem cobrir o rosto do personagem.
- Ativos da própria cena (3D ou peça 2D) ou recorte real do produto. Sem imagem gerada por IA.
- **Produto na capa: só a foto original real** (desde 24/12/2026, 08:42 BRT). PROIBIDO recriar ou modelar o produto em código (2D ou 3D) e proibido mostrar partes internas do produto que não existem no original (`AGENTS.md` › 2.1).

## Proibido
- Pegar um frame do vídeo e só escrever texto por cima.
- Texto, pílula ou selo em cima do rosto do personagem.
- Poluição visual: vários cards, etiquetas soltas, print de marketplace, fundo lavado.
- Capa escura, pálida ou com pouco contraste.

## Como fazer
1. Escolha o momento mais claro do produto ou do mecanismo, **sem** legendas do vídeo.
2. Monte a capa à parte: no 3D, renderize `s_cover()` (o compose prefere `frames/s_cover/f_0001.png`); assunto grande, título na faixa superior da área segura, contraste alto, rosto livre.
3. No `script.json`, preencha `cover` (`atShot` ou `t`, `titleLines`, `pill`) pensando nessa composição, não no frame com overlay do vídeo.
4. No `deliverable.json` de entrega nova, grave `coverNotes` dizendo a composição (assunto, onde está o título, por que o rosto ficou livre).
5. Rode `python tools/validate-cover.py <pasta>` e `node tools/validate-deliverable.mjs <pasta>`.

O `factory mix` gera um rascunho. A entrega só passa se a capa cumprir este guia. Entregas antigas já na `main` não são refeitas.
