# Análise de Referências 3D (YouTube) e Biblioteca de Estilos — Regra 2.0.9

**Data:** 02/01/2027  
**Escopo:** Cruzamento de 3 vídeos de YouTube sobre geração de vídeos 3D virais com Claude/IA contra o pipeline atual do `tiktok-shop-factory`, o feedback real do app (`/api/feedback`) e as revisões `/watch` das entregas recentes.

> **Nota de transparência sobre coleta:** o YouTube bloqueou o download direto dos arquivos `.mp4` por `HTTP 429 / bot-check` no IP deste servidor. A análise foi feita sobre as **transcrições completas palavra por palavra** dos 3 vídeos, as **thumbnails em alta resolução** dos 3 vídeos e as **5 folhas de storyboard (320x180)** extraídas do vídeo 2.

---

## 1. O que cada vídeo ensina

### Vídeo 1 — Thais Monteiro: *Criando VÍDEOS VIRAIS 3D com o CLAUDE de graça* (14:07)
- **Link:** https://www.youtube.com/watch?v=00m2PzicV-I
- **Workflow:** separa **2 agentes/skills** — um *Roteirista Viral* (modela padrões de canais em alta como Rick Clips, Senhor Curioso, Arapuca e Você e Academia a partir de prints dos vídeos mais virais) e um *Editor 3D* (recebe áudio ElevenLabs + roteiro e gera 9:16).
- **Estilo visual e narrativa:** bonequinhos 3D simples em cenários limpos, narrativa em 2ª pessoa de **curiosidade/desafio absurdo** (*"Você virou Faraó do Egito usando um pregador de roupa"*).
- **Lição aplicável ao TikTok Shop:** usar estruturas de desafio/curiosidade em 2ª pessoa (*"O que acontece se você usar X por 30 dias"*) como estilo dedicado (`desafio-curiosidade-absurda`), mantendo o produto apenas em fotos oficiais reais.

### Vídeo 2 — GeekedMurphy: *How to Make Viral 3D Geeked TikTok/Shorts Using Claude (Full Workflow)* (8:21)
- **Link:** https://www.youtube.com/watch?v=ojbi1BGhkdA
- **Workflow:** Claude + Blender MCP + ElevenLabs + Remotion. Compara dois vídeos próprios com o **mesmo personagem e mesmas ferramentas**: um fez **5.000 views** e outro passou de **500.000 views**.
- **Diferenças concretas que explicam a retenção:**
  1. **Mudança de cenário antes de 0:15:** o vídeo de 500k saiu do primeiro lugar aos 15 s; o flop de 5k esperou 31 s.
  2. **5 pilares de roteiro:** erro bobo claro em 6 s → personagem insiste → cenário muda escalando (*Normal → Estranho → Muito Estranho → Impossível*) → todo mundo ao redor leva a sério → final fecha no começo. Palavra engraçada/de impacto **sempre por último** na frase.
  3. **Densidade de cortes e ângulos:** **68 planos em 73 s (~1,07 s/plano)** e **nunca repetir o mesmo ângulo seguido** (*Wide → Close → Extreme Close-Up → Top-Down → Low-Angle*).
  4. **Iluminação de 3 pontos em todo plano:** Key (rosto), Fill (sombras) e Rim (atrás do personagem para destacar no celular).
  5. **Atuação e pálpebras:** pálpebras são o elemento mais expressivo (meio fechadas = desconfiado/cansado; bem abertas = choque); atuar por contraste (*"segura parado e, na palavra exata, muda tudo"*).
  6. **Áudio e legendas:** cortar silêncios até ~**4 palavras/s**, usar timestamps por palavra para travar cortes/expressões, legendas de **1–3 palavras** com cor por função (branco = narrativa, amarelo = impacto, vermelho = choque/CTA) e **SFX só para o que se vê na tela**.
  7. **Prévia rápida + QA no mudo + lista persistente de erros:** renderizar prévia pequena/feia antes do final, assistir no celular **sem som** (a piada/história funciona? mudou de cenário antes de 15 s? algum texto atrás dos botões do TikTok?) e ler a lista de erros antes do próximo vídeo.
  8. **Capas:** olhos grandes, poucas palavras, nunca entregar o final.

### Vídeo 3 — Willian IA: *Como Criar Esses Vídeos 3D Virais com IA (Grátis)* (26:56)
- **Link:** https://www.youtube.com/watch?v=3UbOzkPHcT4
- **Workflow:** biblioteca pré-pronta de assets modulares (personagens, animações universais como parado/andando/apontando/construindo/comemorando/surpreso, casas, prédios, pontes, ruas, veículos) para a IA **montar em vez de criar do zero** (economia de ~10x em tokens/créditos). No vídeo ele usa Three.js; nós aplicamos o mesmo princípio **100% no Blender**.
- **Estilo visual:** **Maquete / Diorama 3D explicativo** com corte de camadas (*cutaway*) e rótulos limpos.
- **Lição crítica de animação:** ao comparar uma geração preguiçosa com uma boa, o que separou o vídeo ruim do viral foi **mostrar o processo físico passo a passo** (material descendo da caçamba, rolo compactando o asfalto) em vez de só girar um objeto parado — reforçando diretamente nossa regra 2.0.8.

---

## 2. Cruzamento com nossas gerações — o que estávamos errando (por impacto × custo)

| # | Problema encontrado (app + `/watch`) | Evidência concreta | Impacto | Custo de correção | Status |
|---|---|---|---|---|---|
| 1 | **Cortes longos demais (4–5,5 s) e planos abertos com chão vazio** | `barbeador-luatek-daling-3d-v1` (planos de 4,6–5,2 s); `probiotico-brightpet-caes-3d-v2` ("muito chão vazio", "cortes meio longos") | Crítico | Baixo | **Aplicado na 2.0.9** (`targetShotSecondsMax <= 3.0`, `sceneChangeBeforeSeconds <= 15`) |
| 2 | **Um único formato para todo produto (sem escolha estruturada de estilo)** | Todos os vídeos saíam no mesmo molde de historinha de 1 cenário | Alto | Baixo | **Aplicado na 2.0.9** (`library/styles/` + `contracts/style-choice.json` + validador) |
| 3 | **Animação/câmera repetida e CTA sem urgência** | Descarte de `enxaguante-royal-echo-id-3d-v1` | Crítico | Baixo | **Já bloqueado na 2.0.7** |
| 4 | **Animação robótica e ações narradas não mostradas** | Descarte de `probiotico-brightpet-caes-3d-v1` | Crítico | Médio | **Já bloqueado na 2.0.8** (`ARMATURE` + `narrationCoverage[]`) |
| 5 | **Iluminação chapada e capas pálidas / produto cortado na borda** | Revisão de `probiotico-brightpet-caes-3d-v2` ("capa pálida", "produto cortado na borda em 2 cenas") | Alto | Baixo | **Aplicado na 2.0.9** (`lightingPlan.threePointLighting` + checagem no mudo) |
| 6 | **Falta de rig de pálpebras e rig genérico para órgãos/objetos** | Necessário para elevar `chibi-escalada-comica` e `orgao-objeto-personificado` | Médio-Alto | Médio | **Pendente em `library/3d/`** (`expr_eyelids_rig_v1`, `light_three_point_rim_v1`, `char_clay_organ_rig_v1`) |
| 7 | **Legendas sem hierarquia de cor (1–3 palavras) e cadência de áudio** | Vídeos sem padrão fixo branco/amarelo/vermelho e ~4 palavras/s | Médio | Baixo | **Documentado na 2.0.9** (próximo passo: padronizar no script de legenda) |

---

## 3. Biblioteca de Estilos 3D (`library/styles/`)

Catálogo oficial em `library/styles/index.json`:
1. `clay-bonequinhos-cotidiano` (`ready`) — Nosso padrão comprovado de bonequinhos de massinha em situações cotidianas.
2. `chibi-escalada-comica` (`needs_components`) — Estilo GeekedMurphy: cabeça expressiva, pálpebras articuladas, 3 luzes fortes, cortes de 1,0–2,0 s, escalada cômica.
3. `maquete-diorama-explicativo` (`ready`) — Estilo Willian IA + nossos cutaways: maquete 3D / corte anatômico mostrando o processo físico passo a passo.
4. `orgao-objeto-personificado` (`needs_components`) — Órgão ou objeto com rosto/rig falando em 1ª pessoa (como o gancho da boca desesperada).
5. `desafio-curiosidade-absurda` (`ready`) — Estilo Thais Monteiro / Rick Clips: desafio ou curiosidade em 2ª pessoa com progresso visual até a virada do produto real.

---

## 4. Rubrica Fixa de Seleção de Estilo

Notas de **1 a 5** por critério (mínimo **3 candidatos** por vídeo; score ponderado de **0 a 100**):
- `product_fit` (**25%**): aderência à categoria e dor do produto.
- `hook_strength` (**20%**): força do gancho nos primeiros 3–6 s.
- `product_clarity` (**15%**): clareza para exibir o produto real em fotos oficiais.
- `production_cost_risk` (**15%**): custo de produção e risco técnico no Blender/RunPod.
- `recent_variety` (**15%**): variedade frente às últimas 5 entregas.
- `feedback_history` (**10%**): histórico de feedback do app (`postado` vs `descartado`).

Validador: `python3 tools/validate-style-choice.py work/<slug>/contracts/style-choice.json` (integrado também ao `tools/validate-delivery.py`).
