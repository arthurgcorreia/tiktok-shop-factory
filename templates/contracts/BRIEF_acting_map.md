# BRIEF — Etapa Isolada de Planejamento de Atuação (`contracts/acting-map.json`)

> **Regra central (desde 30/12/2026, pedido do Arthur):** antes de abrir ou codar qualquer animação no Blender, execute uma etapa **dedicada e isolada** em um contexto limpo (subagente separado, sessão limpa ou passe isolado) recebendo **apenas**:
> 1. O roteiro / falas com tempos (`script.json` / `timeline.json`)
> 2. Os personagens em cena (quem são, personalidade, rig)
> 3. O staging (onde cada personagem está, espaçamento, assento/chão, para onde olham)

## Por que essa etapa é isolada?
Quando quem está programando Blender tenta inventar gestos no meio do código, cai em dois erros opostos: ou deixa bonecos congelados, ou empilha clipes aleatórios e todo mundo parece estar tendo uma convulsão (inclusive quem está escutando). Pensar atuação em contexto limpo obriga cada movimento a ter **motivo, começo, fim e repouso**.

## Princípio de Atuação Natural, Contida e com Propósito
- **Quem fala (`speaker`):** faz **1 ou 2 gestos claros e limpos** apenas nas palavras de ênfase (`emphasisBeats`), com entrada suave (*ease-in*), pequeno *hold* no ápice e retorno suave (*ease-out*) à pose de descanso relaxada (`restPose`). **Holds e pausas são bem-vindos.**
- **Quem escuta (`listener`):** fica **calmo e vivo**, nunca agitando os braços. Mantém braços em repouso (`rest_lap`, `rest_relaxed`, `rest_crossed`, `rest_lean_back`) e reage com respiração sutil, piscadas naturais, contato visual, micro-inclinação de cabeça ou sobrancelha **motivada pelo que o outro acabou de falar**.
- **Proibido:** movimento constante sem motivo, tremor/jitter, gestos genéricos em loop para quem escuta, olhar sem alvo definido.

## O que responder para CADA beat e CADA personagem em tela
Para cada fala/beat (`beats[]`), preencha `acting[Personagem]` respondendo explicitamente:
1. **`emotion` e `intent`:** o que esse personagem está sentindo e o que ele quer nesse momento?
2. **`gaze`:** para onde ele olha, quando começa/termina (`startSec`..`endSec`) e **por quê**?
3. **`face`:** expressão, sobrancelhas, piscadas e **por quê**?
4. **`head`:** ação, ângulos (`yawDeg`, `pitchDeg`), timing e **por quê**?
5. **`torso`:** inclinação/rotação sutil e **por quê**?
6. **`arms`:** pose de repouso (`restPose`), gesto (`gesturePreset`), `emphasisBeats` (máx. 2–3 no falante; 0 no ouvinte), timing e **por quê**?
7. **`hands`:** estado relaxado/aberto (`curl`) e **por quê**?
8. **`why`:** resumo da motivação da atuação inteira desse personagem nesse beat.

## Presets permitidos
- **Repouso / Ouvinte (calmos):** `rest_lap`, `rest_relaxed`, `rest_crossed`, `rest_lean_back`
- **Ênfase do Falante (usados apenas em `emphasisBeats`, retornando ao repouso):** `gesture_calm_open`, `gesture_point_down`, `gesture_palm_up_shrug`, `gesture_disbelief_one_hand`, `gesture_plead_both_hands`, `gesture_dismiss_wave`

## Validação obrigatória (bloqueia produção)
```bash
python3 tools/validate-acting-map.py work/<slug>/contracts/acting-map.json
```
O código de animação (`apply_acting_map_body` e `apply_acting_map_face`) **deve executar esse mapa**, nunca escolher gestos genéricos no escuro.
