
P='/workspace/tiktok-shop-pipeline/'
B='\x60'
def ed(f, pairs):
    s=open(P+f).read()
    for a,b in pairs:
        a=a.replace('BT',B); b=b.replace('BT',B)
        assert a in s, (f,a[:60])
        s=s.replace(a,b)
    open(P+f,'w').write(s)
VOICE="Voz ElevenLabs **Will** BTCstacWqMhJQlnfLPxRG4BT (masculina), SEMPRE no modelo mais novo **eleven_v4** (padrão permanente desde 14/12/2026, pedido do Arthur; substitui a Keren). Boas práticas v4: audio tags em colchetes antes do trecho ([excited], [curious], [surprised], [short pause]…, trocando só quando o tom muda), pontuação para o ritmo (vírgula/ponto/reticências/travessão), MAIÚSCULA rara para ênfase, números e preços na forma escrita normal do pt-BR (o v4 lê certo), sem voice_settings; generations_count 1. Se o eleven_v4 sumir do MCP, usar eleven_v3 e avisar. Tom de explicador animado e rápido (~150 palavras/min+), pode acelerar 5% (atempo 1.05). Timestamps por palavra: BThyperframes transcribeBT (parakeet). No deliverable.json: BTvoice: {name:'Will', voiceId:'CstacWqMhJQlnfLPxRG4', model:'eleven_v4'}BT (o validador confere)."
ed('AGENTS.md',[("42 s com Keren eleven_v4","42 s com Will eleven_v4"),("(Keren, eleven_v4, generations_count 1)","(Will BTCstacWqMhJQlnfLPxRG4BT, eleven_v4 com audio tags, generations_count 1)"),("3. Voz Keren eleven_v4 → atempo","3. Voz **Will BTCstacWqMhJQlnfLPxRG4BT + eleven_v4** (padrão permanente desde 14/12/2026; boas práticas em FORMATO_3D_PADRAO › Áudio) → atempo")])
ed('PRE_RENDER_CHECKLIST.md',[("Voz Keren (eleven_v4),","Voz Will BTCstacWqMhJQlnfLPxRG4BT no eleven_v4 (padrão permanente desde 14/12/2026; BTvoiceBT no deliverable.json),")])
VAL='''if (is3d) {
  // Voz padrão permanente desde 14/12/2026: Will no eleven_v4 (FORMATO_3D_PADRAO.md › Áudio)
  const vo = d.voice || {};
  chk(vo.voiceId === "CstacWqMhJQlnfLPxRG4", BTvoz Will (voiceId CstacWqMhJQlnfLPxRG4; tem DL{vo.voiceId})BT);
  chk(vo.model === "eleven_v4" || (vo.model === "eleven_v3" && vo.v4Unavailable === true), BTmodelo de voz eleven_v4 (tem DL{vo.model})BT);
}
for (const [k, v] of Object.entries(pc))'''.replace('DL','\x24')
ed('tools/validate-deliverable.mjs',[("for (const [k, v] of Object.entries(pc))",VAL)])
print('ok')
