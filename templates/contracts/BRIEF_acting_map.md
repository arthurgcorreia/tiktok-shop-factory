# BRIEF — Etapa Isolada de Mapa de Movimento (`contracts/acting-map.json`)

> **Desde 30/12/2026 (15:21 BRT, decisão do Arthur): bonequinhos simples de massinha são o elenco padrão** (substitui a regra das 14:40). Produções 3D novas usam `schemaVersion: "2.0"` (abaixo), de forma leve. O formato `1.0` descrito mais adiante é legado e só vale como histórico.

## schemaVersion 2.0 — bonequinhos simples de massinha (e animais, objetos, mascotes, explicativos)
Para bonequinhos (`subjectKind: "clay_bonequinho"`), o mapa é **leve**: poucas ações simples e suaves por plano (respirar, piscar, virar a cabeça, acenar, apontar, pular suavemente, trocar expressão da boca), cada uma com tempo e motivo. Lip-sync e mocap não são exigidos.
Rode a etapa em **contexto limpo e isolado**, recebendo apenas o roteiro com tempos, os sujeitos em cena (animal, objeto, mascote, elemento explicativo) e o staging. Não anime nada antes de validar o mapa.

Para cada beat e **cada sujeito em cena, inclusive quem não está falando**, preencha `beats[].motion[Sujeito]`:
1. `role`: `speaker` (conduz a fala), `listener`/`reactor` (ouve ou reage), `narrated` (mostrado enquanto a narração fala) ou `environment`.
2. `emotion`, `intent` e `why`: o que sente, o que quer e por que se move.
3. `attention.target`: para onde a atenção vai (outro sujeito, produto em foto oficial, câmera).
4. `actions[]`: cada ação com `technique` (`camera`, `physics`, `squash_stretch`, `simple_rig`, `transformation`, `object_transform`, `idle_breath`, `facial_simple`, `particles_fx`), `what`, `tStart`, `tEnd` (mínimo 0,35 s, dentro do beat) e `why`.
5. `rest`: como volta ao repouso.

Limites: `speaker` precisa de ≥ 1 ação e no máximo 3 por beat; `listener`/`reactor` no máximo 1 reação sutil. Nada de movimento constante, tremor ou ação genérica.

Estrutura mínima:
```json
{
  "schemaVersion": "2.0",
  "slug": "exemplo-3d",
  "fps": 30,
  "castFormat": "stylized_animals",
  "isolatedPlanningContext": {"isolated": true, "inputsUsed": ["script.json", "subjects", "staging"], "notes": "Planejado em contexto limpo."},
  "subjects": [{"name": "Caramelo", "subjectKind": "animal", "motionStyle": "simple_rig", "personality": "Dramático e calorento"}],
  "staging": {"setting": "Sala quente", "floorZ": 0.0},
  "beats": [{"id": "b1", "tStart": 0.0, "tEnd": 2.5, "motion": {"Caramelo": {"role": "speaker", "emotion": "derretendo", "intent": "pedir socorro", "attention": {"target": "camera"}, "actions": [{"technique": "squash_stretch", "what": "corpo achata e orelhas caem no suspiro", "tStart": 0.4, "tEnd": 1.4, "why": "mostra o calor logo no gancho"}], "rest": "volta a respirar ofegante devagar", "why": "gancho visual do calor"}}}]
}
```
Validação: `python3 tools/validate-acting-map.py work/<slug>/contracts/acting-map.json`.

---

## Legado (schemaVersion 1.0 — atuação humana, aposentado)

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

## Plano de câmera obrigatório por beat (regra permanente desde 01/01/2027, 16:00 BRT)
Nenhum plano pode ter câmera parada ou travada. Todo item em `beats[]` **deve** incluir o objeto `camera`:
- `effect`: um de `slow_push_in`, `zoom_punch`, `focus_rack`, `pan_truck`, `orbit_subtle`, `handheld_drift`, `whip_transition`, `dolly_out_reveal`, `tilt_reveal` (**proibido** `static`, `locked`, `none`, `parada`, `travada`).
- `target`: quem ou o que a câmera foca (ex.: `"Caio"`, `"Bia"`, `"casal"`, `"produto_oficial"`).
- `tStart` / `tEnd`: intervalo em segundos dentro do beat (mínimo 0,30 s).
- `purpose`: motivo narrativo do efeito (ex.: *"aproxima no rosto da Bia quando ela estranha a blusa velha"*).
- `easing`: um de `ease_in_out`, `ease_out`, `ease_in`, `smoothstep`, `cubic_out`, `linear_gentle`, `punch_out`.
- `intensity` (opcional, 0,35..1,8): intensidade contida e elegante — nunca tremor rápido ou enjoativo.
- Use o componente reutilizável `anim_camera_moves_v1` (`library/3d/animations/camera_moves_v1.py`) para aplicar `beat["camera"]` direto no Blender.

## Regra 2.0.7
Cada acao declara clip. Nao repita o mesmo clip em acoes seguidas do mesmo personagem. Nao repita o mesmo efeito de camera em beats consecutivos ou proximos (distancia ate 2), e nao deixe um efeito passar de 30% dos beats. Com 6 ou mais beats, use pelo menos 5 efeitos distintos.

### Regra 2.0.8 — Animação esquelética e cobertura visual da narração
- Todo ser vivo (`clay_bonequinho`, `animal`) precisa de `motionStyle: "skeletal_rig"` e `armature: true` (proibido `technique: "object_transform"`).
- Cada beat exige `shows` descrevendo o que aparece na tela, e o mapa exige `narrationCoverage[]` (`{phrase, beatId, visualAction}`) cobrindo cada ação dita na narração.
