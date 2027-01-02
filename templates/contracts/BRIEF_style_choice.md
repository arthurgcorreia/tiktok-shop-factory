# BRIEF — Etapa Obrigatória de Seleção de Estilo 3D (`contracts/style-choice.json`)

**Regra 2.0.9 (AGENTS.md):** antes de escrever `contracts/story.json` e `contracts/acting-map.json`, escolha o melhor estilo 3D Blender em `library/styles/index.json` usando a rubrica fixa abaixo.

## Rubrica fixa (notas de 1 a 5; score ponderado de 0 a 100)

| Critério | ID | Peso | Como pontuar |
|---|---|---:|---|
| Aderência à categoria e dor | `product_fit` | 25% | 5 = encaixe natural com a dor do produto; 1 = forçado |
| Força do gancho (0–6 s) | `hook_strength` | 20% | 5 = para o scroll no 1º segundo; 1 = abertura lenta |
| Clareza do produto real | `product_clarity` | 15% | 5 = foto oficial entra limpa e legível; 1 = produto some |
| Custo e risco no Blender/RunPod | `production_cost_risk` | 15% | 5 = estilo `ready` com assets prontos; 2–3 = exige construir componente novo |
| Variedade (últimas 5 entregas) | `recent_variety` | 15% | 5 = não usado nas últimas 5; 2 = usado recentemente; 1 = igual ao último vídeo |
| Histórico de feedback do app | `feedback_history` | 10% | 5 = padrão com `postado` sem descarte; 1 = padrão ligado a `descartado` |

Fórmula: `weightedScore = round(sum((score / 5.0) * weight for criterion), 2)`.

## Regras de aprovação
1. Avalie **pelo menos 3 estilos candidatos** distintos cadastrados em `library/styles/index.json`.
2. Escolha o estilo com maior `weightedScore` (se houver exceção, ex.: pedido expresso do Arthur na Fila, preencha `overrideReason` com >= 20 caracteres).
3. Se o estilo escolhido estiver com `status: "needs_components"`, liste em `missingComponentsPlan` exatamente o que será construído na `library/3d/` antes de animar.
4. Defina `pacingPlan` com `targetShotSecondsMax <= 3.0` e `sceneChangeBeforeSeconds <= 15`, e `lightingPlan` com `threePointLighting: true` (Key + Fill + Rim).
5. Salve em `work/<slug>/contracts/style-choice.json`, copie para `deliveries/<slug>/contracts/style-choice.json` na entrega e valide com:

```bash
python3 tools/validate-style-choice.py work/<slug>/contracts/style-choice.json
```
