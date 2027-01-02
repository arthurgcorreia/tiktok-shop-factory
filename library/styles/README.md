# Biblioteca de Estilos 3D (`library/styles/`)

Todos os estilos desta biblioteca são **100% 3D no Blender** e obedecem às regras duras de `AGENTS.md` (zero IA de imagem/vídeo, produto somente em fotos oficiais reais, animação esquelética em todo ser vivo, 100% da narração mostrada na tela, câmera sempre viva sem repetição, CTA gritada desesperada).

## Estilos disponíveis

| ID | Nome | Status Blender | Ritmo alvo | Melhor para |
|---|---|---|---|---|
| `clay-bonequinhos-cotidiano` | Bonequinhos de Massinha — Cotidiano Identificável | `ready` | 1,5–2,8 s/plano | Moda, conforto, casa, autocuidado, pets |
| `chibi-escalada-comica` | Chibi Expressivo — Escalada Cômica | `needs_components` | 1,0–2,0 s/plano | Constrangimentos (hálito, suor, barba, sono, encontros) |
| `maquete-diorama-explicativo` | Maquete / Diorama 3D Explicativo (Cutaway) | `ready` | 1,4–2,6 s/plano | Saúde, skincare, probióticos, limpeza, gadgets |
| `orgao-objeto-personificado` | Órgão ou Objeto Personificado (1ª Pessoa) | `needs_components` | 1,2–2,4 s/plano | Higiene bucal, pele, cabelo, intestino, limpeza |
| `desafio-curiosidade-absurda` | Desafio / Curiosidade Absurda em 2ª Pessoa | `ready` | 1,3–2,5 s/plano | Fitness, cozinha, limpeza rápida, gadgets curiosos |

## Etapa obrigatória de Seleção de Estilo (Regra 2.0.9)

Antes de escrever `contracts/story.json` e `contracts/acting-map.json`, avalie **pelo menos 3 estilos candidatos** com a rubrica fixa em `library/styles/index.json`, gere `work/<slug>/contracts/style-choice.json` e valide com:

```bash
python3 tools/validate-style-choice.py work/<slug>/contracts/style-choice.json
```

Consulte `templates/contracts/BRIEF_style_choice.md` para o passo a passo completo.
