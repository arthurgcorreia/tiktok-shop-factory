# FORMATO 2D — replicar a referência (desde 28/12/2026)

Desde 28/12/2026 o 2D **não** é o padrão de produção. Use este formato só quando pedido, ou quando a referência for 2D. O vídeo 2D replica a construção do original. A família fixa `2d-v2-infografico` deixou de ser obrigatória: ela produziu vídeos iguais (`garrafa-termica-calor-2d-v1`, `cera-cabelo-fixacao-2d-v1`) e o Arthur reprovou.

## Antes de montar
1. `factory analyze <link>` e `factory blueprint <slug>`.
2. Preencha `contracts/reference-blueprint.json` cena a cena.
3. Escreva o roteiro com `narrationPlan` (1, 2 ou 3 vozes) antes de `factory voice`.

## Montagem
- Contrato: `work/<slug>/contracts/scenes2d.json`.
- Caminho padrão: `"piece": "custom"` e HTML próprio em `work/<slug>/scenes/<shot>.html`, copiando enquadramento, paleta, personagem, cortes e legendas da referência.
- Peças de `library/pieces/` só entram se coincidirem com o original e estiverem validadas.
- **PROIBIDO** montar vídeo novo com no mínimo 6 peças da família `2d-v2-infografico` (`split-vs`, `day-timeline`, `hero-scene`, `xray-mechanism`, `gauge-meter`, `compare-items`, `product-scale`, `cta-pedestal`). `tools/visual-reference-qa.py` bloqueia essa repetição em entrega nova.
- Produto só em foto ou vídeo original real (`AGENTS.md` › 2.1).
- Edição de alto nível adaptável (`AGENTS.md` › 2.4) e formatos drop/surpresa (`AGENTS.md` › 2.5) valem também no 2D, sem template fixo.
- Sem imagem ou vídeo gerado por IA.
- Encode 1080x1920, 30 fps.

## O que ficou no acervo (histórico, não molde)
As peças `2d-v2-infografico` e o primeiro vídeo `deliveries/hand-grip-2d-v1/` ficam como histórico. Não são o visual padrão.

## Produto real: PROIBIDO recriar ou modelar o produto em código (obrigatório desde 24/12/2026, 08:42 BRT, pedido do Arthur)
- **PROIBIDO recriar ou modelar o produto em código** em 2D (SVG, HTML, CSS, Canvas, peças da `library/`, HyperFrames).
- **PROIBIDO inventar ou mostrar peças/mecanismos internos do produto que não existem no produto original.**
- **Sempre que falar do produto ou mostrá-lo em tela**, inclusive na capa (`cover.jpg`), **use APENAS as imagens/fotos ou os vídeos originais reais do produto**.
- Pode ilustrar em 2D o que **não** é o produto: personagem, anatomia, objetos de contexto, metáforas, cenários e gráficos.
- Regra completa: `AGENTS.md` › 2.1.

## Comandos
- `/3d` → `python factory.py 3d <link>` (padrão desde 28/12/2026)
- `/2d` → `python factory.py 2d <link>` (só quando pedido)
- `python factory.py blueprint <slug>`

## Mapa de Elementos, Animação 100% e SFX por Animação (obrigatório desde 29/12/2026, pedido do Arthur)
1. **100% dos elementos animados (zero estáticos):** todo elemento em tela — personagens, ícones, produto (foto real), textos, badges, fundos, gráficos e props — precisa ter animação de entrada + movimento contínuo/idle. Personagem falante precisa declarar e executar `lipSync`, `blink`, `headMotion`, `bodyMotion`, `gestures` e `idle`.
2. **Mapa obrigatório antes do render (`contracts/element-map.json`):** siga `templates/contracts/element-map.schema.json` e valide com `python3 tools/validate-element-map.py work/<slug>/contracts/element-map.json --project work/<slug>/hf`. O comando `render2d` recusa renderizar sem o mapa válido.
3. **SFX em toda entrada/movimento/animação:** cada evento de animação no mapa precisa ter SFX correspondente alinhado (`<= 0,15 s`) no mix (exceto `drop-aura`, somente música).

4. **Personagem = união de componentes (`components[]`):** todo personagem (inclusive bactérias/mascotes não falantes) precisa listar e animar separadamente olhos/pupilas/pálpebras, boca (expressões e/ou lip-sync), sobrancelhas, corpo e membros/espinhos. `tools/validate-element-map.py` reprova se qualquer sub-componente não estiver animado no HTML/JS.
5. **Proibido usar formas geométricas brutas como placeholder:** todo elemento declara `visualQuality` (`illustration`, `photo`, `texture`, `effect`, `text`, `ui-justified`). Nunca use retângulo/quadrado branco descendo como raspagem; siga a biblioteca em `docs/EFEITOS_2D_PROFISSIONAIS.md` (máscara curva acompanhando o produto, textura orgânica, partículas de resíduo, sombras e brilhos).
