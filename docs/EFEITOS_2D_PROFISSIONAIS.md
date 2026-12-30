# Biblioteca de Efeitos 2D Profissionais (HyperFrames / SVG / GSAP)

**Regra permanente (desde 29/12/2026, 22:36 BRT, pedido do Arthur):**
1. **Personagem = União de Componentes:** nenhum personagem (seja humano, mascote ou bactéria) pode ser animado apenas como bloco inteiro. Todo personagem precisa separar, mapear em `components[]` no `element-map.json` e animar individualmente: olhos/pupilas/pálpebras (piscar e olhar), boca (expressões e/ou lip-sync), sobrancelhas, corpo (squash & stretch / respiração) e membros/espinhos.
2. **Proibido usar formas geométricas brutas como placeholder:** nunca use um retângulo branco descendo como efeito de raspagem, nem quadrados/círculos chapados onde um elemento ilustrado, texturizado ou com física orgânica entrega muito mais impacto visual.

---

## 1. Raspagem / Limpeza Orgânica (Scraping / Wiping)
- **NUNCA faça:** `<clipPath><rect .../></clipPath>` descendo em linha reta sobre uma forma lisa.
- **COMO FAZER (padrão profissional):**
  1. **Base ilustrada rica:** desenhe a superfície limpa com gradiente anatômico/realista, sulco/volume central, brilho especular e clusters de textura (ex.: papilas linguais em relevo).
  2. **Camada de sujeira/saburra orgânica:** construa a cobertura com múltiplos blobs irregulares, textura granulada/espumosa e bordas orgânicas semi-translúcidas (nunca um bloco chapado).
  3. **Máscara curva acompanhando a ferramenta real:** use `<clipPath><path d="M... Q... ..."/></clipPath>` cujo contorno acompanha o arco exato do produto real (ex.: o arco em U do raspador de inox).
  4. **Resíduo acumulado + partículas na borda:** adicione um cordão orgânico de resíduo que cresce e acompanha a curva do raspador enquanto ele desce, além de partículas/gotículas que se soltam e desaparecem com SFX de sucção/limpeza.

## 2. Personagens Rigados por Componentes (Olhos, Pupilas, Boca, Espinhos/Membros)
- Separe cada sub-parte em um `<g id="...">` próprio **dentro de um wrapper de posição** (`<g transform="translate(x,y)"><g id="char-root">...`) para que os tweens do GSAP nunca sobrescrevam a posição base.
- **Olhos e Pálpebras:** anime `scaleY: 0.08` em piscadas naturais (`#char-eyes` ou `#char-eyelids`) e mova `#char-pupils` (`x/y`) para olhar em direção à ameaça/produto.
- **Boca expressiva:** troque estados via opacidade/escala entre `#char-mouth-grin` (sorrindo/deboche) e `#char-mouth-scared` (boca aberta em O / pânico quando a ferramenta se aproxima), ou anime abertura silábica para personagens falantes.
- **Corpo e Espinhos/Membros:** aplique squash & stretch (`scaleX/scaleY`) no corpo e oscilação/rotação independente nos espinhos, braços e cabeça.

## 3. Líquidos, Espuma e Gotas
- Use curvas Bézier animadas (menisco ondulante), brilho especular branco semi-transparente no contorno e gotas em formato de lágrima seguindo arco parabólico com `ease: "power2.in"`.

## 4. Fumaça, Vapor e Gases Tóxicos
- Combine 3+ camadas de nuvens orgânicas com `<filter><feGaussianBlur .../></filter>`, escalas alternadas e subida contínua escalonada (stagger), sem círculos rígidos sem suavização.

## 5. Partículas, Brilhos e Revelações de Textura
- Use estrelas de 4/8 pontas com núcleo brilhante, grãos/gotículas ilustrados com contorno e sombra, e animações de entrada elásticas (`back.out`) acompanhadas de SFX (`reveal-sparkle`, `popup-bubble-pop`).

## 6. Upgrade de Elementos de Apoio (Pedestais, Barras, Bueiros, Badges)
- **Pedestal:** adicione sombra de contato no topo, gradiente cilíndrico realista, reflexo vertical metálico/porcelana e base chanfrada.
- **Bueiro:** grade metálica com chanfro, profundidade escura interna, asfalto/meio-fio texturizado e névoa verde suavizada saindo entre as barras.
- **Barras/Medidores:** cápsulas com brilho interno, marcações de escala (ticks), indicador deslizante brilhante e justificativa explícita `visualQuality: "ui-justified"` no `element-map.json`.
