#!/usr/bin/env node
// Uso: node tools/validate-deliverable.mjs <pasta-do-video>   (falha com exit 1 se qualquer regra for violada)
import fs from "node:fs"; import { fileURLToPath } from "node:url"; import path from "node:path"; import { execFileSync } from "node:child_process";
const dir = process.argv[2]; if (!dir) { console.error("uso: validate-deliverable.mjs <pasta>"); process.exit(2); }
const errs = [], ok = [], warns = [];
const chk = (c, msg) => (c ? ok : errs).push(msg);
let d; try { d = JSON.parse(fs.readFileSync(path.join(dir, "deliverable.json"), "utf8")); } catch (e) { console.error("FALHA: deliverable.json ausente/inválido: " + e.message); process.exit(1); }
const s = (v) => typeof v === "string" && v.trim().length > 0;
const is3d = d.format === "3d-explainer";
// 2D (library/pieces + HyperFrames) é modo OPCIONAL secundário: mesmas regras do 3D, só troca o formato visual
const is2d = d.format === "2d-hyperframes";
const isNew = is3d || is2d;
const strictTags = isNew && String(d.createdAt || "9999") >= "2026-12-15";
const extractTagCount = (map, tag) => {
  if (!map || typeof map !== "object" || Array.isArray(map)) return null;
  const norm = {};
  for (const [k, v] of Object.entries(map)) {
    norm[String(k).trim().replace(/^#+/, "").toLowerCase()] = v;
  }
  const v = norm[String(tag).trim().replace(/^#+/, "").toLowerCase()];
  if (Number.isInteger(v) && v >= 0) return v;
  if (v && typeof v === "object" && !Array.isArray(v)) {
    for (const k of ["videoCount", "posts", "count"]) {
      if (Number.isInteger(v[k]) && v[k] >= 0) return v[k];
    }
  }
  return null;
};
chk(s(d.productName), "productName presente");
const tiktokVideoRe = /^https?:\/\/(?:(?:vt|vm)\.tiktok\.com\/[A-Za-z0-9]+\/?|(?:www\.|m\.)?tiktok\.com\/@[^/\s]+\/video\/\d+|(?:www\.|m\.)?tiktok\.com\/v\/\d+)(?:[/?#].*)?$/i;
const refCandidate = (() => {
  const pick = (v) => {
    if (!v) return "";
    if (typeof v === "string") return v.trim();
    if (typeof v === "object") return String(v.referenceUrl || v.resolved || v.url || v.link || "").trim();
    return "";
  };
  return pick(d.referenceUrl) || pick(d.reference);
})();
const strictReference = String(d.createdAt || "9999") >= "2026-12-27";
if (strictReference || d.referenceUrl) {
  chk(tiktokVideoRe.test(refCandidate), `referenceUrl do TikTok presente (tem ${refCandidate || "vazio"})`);
}
// audioUrl / audioLabel: opcionais desde 28/12/2026. Entrega sem som reutilizado do TikTok passa.
const tiktokAudioRe = /^https?:\/\/(?:(?:vt|vm)\.tiktok\.com\/[A-Za-z0-9]+\/?|(?:www\.|m\.)?tiktok\.com\/t\/[A-Za-z0-9]+\/?|(?:www\.|m\.)?tiktok\.com\/music\/[^/\s?#]+|(?:www\.|m\.)?tiktok\.com\/@[^/\s]+\/video\/\d+|(?:www\.|m\.)?tiktok\.com\/v\/\d+)(?:[/?#].*)?$/i;
if (d.audioUrl !== undefined && d.audioUrl !== null) {
  const audioUrl = String(d.audioUrl || "").trim();
  chk(audioUrl.length > 0, "audioUrl vazio (omita o campo ou preencha um link do TikTok)");
  if (audioUrl) chk(tiktokAudioRe.test(audioUrl), `audioUrl do TikTok válido (tem ${audioUrl})`);
}
if (d.audioLabel !== undefined && d.audioLabel !== null) {
  chk(String(d.audioLabel || "").trim().length > 0, "audioLabel vazio (omita o campo ou preencha o nome do som)");
  chk(String(d.audioUrl || "").trim().length > 0, "audioLabel exige audioUrl");
}
const editFormat = String(d.editFormat || "reference").trim().toLowerCase().replace(/_/g, "-");
const ft = d.followReferenceTiming;
const ftValid = !!ft && typeof ft === "object" && Number.isFinite(ft.durationS) && ft.durationS >= 25 && ft.durationS <= 90
  && Number.isFinite(ft.productRevealPct) && ft.productRevealPct >= 0 && ft.productRevealPct <= 1
  && typeof ft.referenceUrl === "string" && ft.referenceUrl === refCandidate
  && (!d.referenceBlueprint || (Math.abs(Number(d.referenceBlueprint.durationS) - ft.durationS) <= 0.5
      && Math.abs(Number(d.referenceBlueprint.productRevealPct) - ft.productRevealPct) <= 0.02));
if (ft != null) chk(ftValid, "followReferenceTiming corresponde à decupagem da referência");
const dropFormat = editFormat === "drop-aura" || editFormat === "surprise-reveal" || editFormat === "drop" || editFormat === "surprise" || editFormat === "phonk" || editFormat === "surpresa";
const isAuraDrop = editFormat === "drop-aura" || editFormat === "drop" || editFormat === "aura" || editFormat === "phonk";
const auraToolRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
let auraMusicOnly = false;
let auraErrors = [];
{
  const fmtAura = String(d.editFormat || d.viralFormat || d.edit_format || "").trim().toLowerCase().replace(/_/g, "-");
  if (["drop-aura", "drop", "aura", "phonk"].includes(fmtAura)) {
    let ran = false;
    for (const bin of [process.env.PYTHON, "python3", "python"].filter(Boolean)) {
      try {
        const code = "import json,sys; sys.path.insert(0,sys.argv[1]); from tsf import aura_rules as r; p=sys.argv[2]; d=json.load(open(p+'/deliverable.json',encoding='utf-8')); a=r.applies(d,p); print(json.dumps({'applies':a,'errors':r.check_deliverable(p,d) if a else []}))";
        const result = JSON.parse(execFileSync(bin, ["-c", code, auraToolRoot, path.resolve(dir)], { encoding: "utf8", cwd: auraToolRoot }));
        auraMusicOnly = result.applies;
        auraErrors = result.errors;
        ran = true;
        break;
      } catch (e) {
        if (e && e.code === "ENOENT") continue;
        auraMusicOnly = true;
        auraErrors = ["validação Aura Drop não rodou: " + String(e.stderr || e.message || e).trim()];
        ran = true;
        break;
      }
    }
    if (!ran) { auraMusicOnly = true; auraErrors = ["validação Aura Drop não rodou: python ausente"]; }
  }
}
if (auraMusicOnly && !isAuraDrop) chk(false, 'use editFormat = "drop-aura" para identificar o formato Aura Drop');
const auraStrict = isAuraDrop && (String(d.createdAt || "") >= "2026-12-29" || !!d.auraOverlay);
if (d.editFormat !== undefined && d.editFormat !== null && String(d.editFormat).trim() !== "") {
  chk(["reference", "drop-aura", "surprise-reveal", "drop", "surprise", "phonk", "surpresa", "explainer"].includes(editFormat), `editFormat conhecido (tem ${d.editFormat})`);
}
// searchTerm: retrocompatível. Entrega antiga pode ter; entrega nova não exige e não usa Creator Search Insights.
if (d.searchTerm !== undefined && d.searchTerm !== null && String(d.searchTerm).trim() === "") {
  chk(false, "searchTerm vazio (omita o campo ou preencha; não é obrigatório em entrega nova)");
}
chk(s(d.caption), "caption presente");
const tags = (d.caption || "").match(/#[\p{L}\p{N}_]+/gu) || [];
chk(tags.length >= 1 && tags.length <= 5, `no máximo 5 hashtags (tem ${tags.length})`);
const forbidden = ["#fyp", "#foryou", "#foryoupage", "#viral", "#fy", "#parati", "#pravoce"];
const bad = tags.filter((t) => forbidden.includes(t.toLowerCase()));
chk(bad.length === 0, "sem hashtags proibidas" + (bad.length ? " (achou " + bad.join(" ") + ")" : ""));
chk(new Set(tags.map((t) => t.toLowerCase())).size === tags.length, "hashtags sem repetição");
if (strictTags) {
  const brCount = tags.filter((t) => t.toLowerCase() === "#tiktokshopbrasil").length;
  const shopCount = tags.filter((t) => /tiktokshop/i.test(t)).length;
  chk(brCount === 1 && shopCount === 1, "exatamente 1 hashtag #tiktokshopbrasil (sem outra tag de tiktokshop)");
} else {
  chk(tags.some((t) => /tiktokshop/i.test(t)), "1 hashtag de TikTok Shop");
}
if (strictTags || (d.hashtagCounts !== undefined && d.hashtagCounts !== null)) {
  const hc = d.hashtagCounts && typeof d.hashtagCounts === "object" && !Array.isArray(d.hashtagCounts) ? d.hashtagCounts : null;
  chk(!!hc, "hashtagCounts presente no deliverable.json");
  if (hc) {
    const seenTags = new Set();
    for (const t of tags) {
      const tl = t.toLowerCase();
      if (seenTags.has(tl)) continue;
      seenTags.add(tl);
      const n = extractTagCount(hc, t);
      chk(n !== null, `hashtagCounts tem contagem inteira para ${t}`);
      if (n !== null) {
        chk(n >= 15000, `hashtag ${t} ≥ 15.000 posts (tem ${n})`);
        if (n < 50000) warns.push(`hashtag ${t} tem ${n} posts (alvo ≥ 50.000)`);
      }
    }
  }
}
const text = (d.caption || "").replace(/#[\p{L}\p{N}_]+/gu, "").trim();
chk([...text].length <= 110, `texto da legenda curto (≤ ~100 caracteres, tem ${[...text].length})`);
const cta = d.cartCta || "";
chk(/^[A-ZÀ-Ý0-9 ]+ AQUI$/.test(cta), "cartCta em CAIXA ALTA terminando em ' AQUI'");
chk(cta.length <= 30, "cartCta ≤ 30 caracteres");
chk(!/CARRINHO|LARANJA|VERMELHO|BOT[AÃ]O|AMARELO|VERDE|ROSA/.test(cta), "cartCta não cita carrinho/cor/botão");
const pc = d.prerenderChecks || {};
// Formato obrigatório desde 14/12/2026: explicador 3D (FORMATO_3D_PADRAO.md). O formato antigo só passa se marcado como legado.
chk(is3d || is2d || d.format === "legacy-pain-hook", `format = "3d-explainer" (padrão) ou "2d-hyperframes" (opcional) (tem ${d.format})`);
const replicate = String(d.createdAt || "") >= "2026-12-27" && !!(d.narrationPlan || d.referenceReplication || d.referenceBlueprint);
const req = isNew
  ? (replicate
      ? ["followsReferenceConstruction", "hookHowItWorks2s", "realProductCutoutLate", "socialProof", "commentQuestion", "visualChangeEvery3s", "noAiImageVideo", "sfxLayerStandard", "cartCtaFormat", "maxFiveHashtags", "coverDeliverable"]
      : [is2d ? "format2dLego" : "format3dExplainer", "hookHowItWorks2s", "crossSectionMechanism", "satisfyingResult", "mythBusting", "wrongWayCompared", "realProductCutoutLate", "socialProof", "commentQuestion", "visualChangeEvery3s", "noAiImageVideo", "sfxLayerStandard", "cartCtaFormat", "maxFiveHashtags", "coverDeliverable"])
  : ["hookRealPain2s", "beforeAfterInUse", "friendStoryVoice", "sfxLayerStandard"];
if (auraMusicOnly) {
  const i = req.indexOf("sfxLayerStandard");
  if (i >= 0) req[i] = "musicOnlyBeatSync";
}
for (const k of req) chk(pc[k] === true, `prerenderChecks.${k} = true`);
// Histórias originais com bonequinhos (AGENTS.md 2.0 e 2.0.4): 45–60 s é alvo,
// 25–90 s é aceito; o produto real entra quando a história pede.
const clayStory = (() => {
  if (!is3d) return false;
  let cast = d.castFormat;
  let original = false;
  try {
    const st = JSON.parse(fs.readFileSync(path.join(dir, "contracts", "story.json"), "utf8"));
    cast = cast || st.castFormat;
    original = st.situation?.originalStory === true;
  } catch {}
  return original && ["clay_bonequinhos", "mixed_bonequinhos"].includes(cast);
})();
if (isNew) {
  if (ftValid) {
    chk(typeof d.productRevealPct === "number" && Math.abs(d.productRevealPct - ft.productRevealPct) <= 0.10, "produto real entra no momento da referência (" + ft.productRevealPct + "; tem " + d.productRevealPct + ")");
  } else if (clayStory) {
    chk(typeof d.productRevealPct === "number" && d.productRevealPct >= 0 && d.productRevealPct < 1, `produto real entra durante a história original (${d.productRevealPct})`);
  } else if (dropFormat) {
    chk(typeof d.productRevealPct === "number" && d.productRevealPct >= 0.28 && d.productRevealPct <= 0.88, `produto real entra no drop/virada, 28–88% (${d.productRevealPct})`);
  } else {
    chk(typeof d.productRevealPct === "number" && d.productRevealPct >= 0.65 && d.productRevealPct <= 0.85, `produto real entra entre 65–85% (${d.productRevealPct})`);
  }
  // Sem número real de vendas NÃO se inventa selo (AGENTS.md): aceita socialProofUnavailable = true sem socialProofText
  chk(/vendid/i.test(d.socialProofText || "") || (d.socialProofUnavailable === true && !d.socialProofText), "socialProofText com '+X mil vendidos' (ou socialProofUnavailable sem selo inventado)");
  chk(/\?\s*$/.test(d.commentQuestion || ""), "commentQuestion termina com '?'");
  if (!isAuraDrop) {
    chk(!/laranja|carrinho/i.test(d.spokenCta || ""), "CTA falado sem 'carrinho laranja'/cor");
    chk(new RegExp(cta.replace(/ AQUI$/, ""), "i").test(d.spokenCta || ""), "CTA falado usa o nome do produto do cartCta");
  }
}
if (isNew && isAuraDrop) {
  // Padrão Aura Drop Phonk (29/12/2026): sem narração, som TikTok obrigatório, texto único centralizado branco com contorno preto (TikTok Sans)
  const vo = d.voice || {};
  chk(vo.narration === false || (!vo.voiceId && !vo.model), "Aura Drop sem narração (voice.narration = false)");
  chk(s(d.audioUrl), "Aura Drop exige audioUrl do phonk no TikTok");
  if (auraStrict) {
    const ao = d.auraOverlay && typeof d.auraOverlay === "object" ? d.auraOverlay : null;
    chk(!!ao, "Aura Drop exige auraOverlay no deliverable.json (texto fixo centralizado estilo TikTok Classic)");
    if (ao) {
      const ct = String(ao.centeredText || "").trim();
      chk(ct.length >= 6 && [...ct].length <= (auraMusicOnly ? 70 : 55), `auraOverlay.centeredText curto e presente (6–${auraMusicOnly ? 70 : 55} caracteres; tem ${[...ct].length})`);
      chk(ao.fixedCenter === true, "auraOverlay.fixedCenter = true (texto fixo no centro da tela)");
      chk(ao.singleOverlay === true, "auraOverlay.singleOverlay = true (apenas um texto fixo, sem múltiplas legendas)");
      chk(ao.noProductExplanation === true, "auraOverlay.noProductExplanation = true (sem explicar o produto)");
      const tc = String(ao.textColor || "").trim().toLowerCase();
      chk(tc === "#ffffff" || tc === "#fff" || tc === "white", `auraOverlay.textColor branco #FFFFFF (tem ${ao.textColor})`);
      const sc = String(ao.strokeColor || "").trim().toLowerCase();
      chk(sc === "#000000" || sc === "#000" || sc === "black", `auraOverlay.strokeColor contorno preto #000000 (tem ${ao.strokeColor})`);
      chk(Number(ao.strokeWidth) >= 2, `auraOverlay.strokeWidth >= 2 px (tem ${ao.strokeWidth})`);
      chk(/tiktok\s*sans/i.test(String(ao.fontFamily || "")), `auraOverlay.fontFamily usa TikTok Sans (tem ${ao.fontFamily})`);
    }
  }
} else if (isNew) {
  // Voz padrão permanente desde 14/12/2026: Will no eleven_v4 (FORMATO_3D_PADRAO.md › Áudio)
  const vo = d.voice || {};
  if (!replicate) chk(vo.voiceId === "CstacWqMhJQlnfLPxRG4", `voz Will (voiceId CstacWqMhJQlnfLPxRG4; tem ${vo.voiceId})`);
  else chk(s(vo.voiceId), `voiceId do narrador presente (tem ${vo.voiceId})`);
  chk(vo.model === "eleven_v4" || (vo.model === "eleven_v3" && vo.v4Unavailable === true), `modelo de voz eleven_v4 (tem ${vo.model})`);
  // Elenco multi-voz (desde 22/12/2026): se houver vo.cast, bloquear vozes rejeitadas e exigir campos + eleven_v4
  if (vo.cast !== undefined) {
    const rejectedIds = new Set([
      "33B4UnXyTNbgLmdEDh5P", "36rVQA1AOIPwpA3Hg1tC", "rpNe0HOx7heUulPiOEaG",
      "Qrdut83w0Cr152Yb4Xn3", "o1OFbwdvCgUIEgO4HfqF", "7lu3ze7orhWaNeSPowWx",
      "SVgp5d1fyFQRW1eQbwkq", "TKhYICZ7DQCllNhOa4DT", "GIuLCSVfgJaUuh7hYOY8",
      "4za2kOXGgUd57HRSQ1fn",
    ]);
    const rejectedNameRe = /\b(keren|matheus|diego|paulo\s+radames|lucas|lend[aá]rio)\b/i;
    chk(Array.isArray(vo.cast), "voice.cast é uma lista");
    if (Array.isArray(vo.cast)) {
      vo.cast.forEach((c, i) => {
        const tag = `voice.cast[${i}]`;
        chk(!!c && typeof c === "object" && s(c.speaker) && s(c.voiceId) && s(c.voiceName), `${tag} tem speaker, voiceId e voiceName`);
        if (c && typeof c === "object") {
          const normName = String(c.voiceName || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "");
          chk(!rejectedIds.has(c.voiceId) && !rejectedNameRe.test(normName), `${tag} (${c.voiceName || c.voiceId}) não usa voz rejeitada`);
          chk(c.model === "eleven_v4" || (c.model === "eleven_v3" && vo.v4Unavailable === true), `${tag} usa modelo eleven_v4 (tem ${c.model})`);
        }
      });
    }
  }
}
if (is2d) {
  // Modo 2D: peças validadas, ou cena custom que replica a referência (desde 28/12/2026)
  const pcs = d.render?.pieces || [];
  chk(pcs.length >= 1, "render.pieces lista as peças 2D usadas");
  const rootDir = (() => { let x = path.resolve(dir); for (let i = 0; i < 8; i++) { if (fs.existsSync(path.join(x, "library", "index.json"))) return x; const up = path.dirname(x); if (up === x) break; x = up; } return null; })();
  if (!rootDir) chk(false, "library/index.json encontrado (peças 2D validadas)");
  else { const idx = JSON.parse(fs.readFileSync(path.join(rootDir, "library", "index.json"), "utf8")).pieces || {}; for (const pc of pcs) { if (pc === "custom" && replicate) continue; chk(idx[pc]?.passed === true, "peça 2D " + pc + " validada no library/index.json"); } }
}
if (replicate) {
  if (!isAuraDrop) {
    const plan = d.narrationPlan || {};
    chk(plan && typeof plan === "object" && [1, 2, 3].includes(Number(plan.voiceCount)), "narrationPlan.voiceCount = 1, 2 ou 3");
    chk(Array.isArray(plan.lines) && plan.lines.length >= 4, "narrationPlan.lines divide as falas por cena");
  }
  const rep = d.referenceReplication || {};
  for (const k of ["hook", "visualStyle", "characters", "sets", "palette", "framing", "camera", "cuts", "transitions", "captions", "narrative", "voices", "sound"]) {
    chk(s(rep[k]), `referenceReplication.${k} preenchido`);
  }
}
for (const [k, v] of Object.entries(pc)) chk(v === true, `prerenderChecks.${k} não pode ser false`);
function repoRoot(start) {
  let d = path.resolve(start);
  for (let i = 0; i < 8; i++) {
    if (fs.existsSync(path.join(d, "factory.py")) && fs.existsSync(path.join(d, "tools", "tiktok_insights"))) return d;
    const parent = path.dirname(d);
    if (parent === d) break;
    d = parent;
  }
  return null;
}
function ingestGate(out) {
  for (const line of String(out || "").split(/\r?\n/)) {
    if (line.startsWith("FALHA ")) errs.push(line.slice(6));
    else if (line.startsWith("ok ")) ok.push(line.slice(3));
    else if (line.startsWith("AVISO ")) warns.push(line.slice(6));
  }
}
{
  const root = repoRoot(dir);
  if (!root) warns.push("retenção: pasta fora do repo, checagem ignorada");
  else {
    const bins = [process.env.PYTHON, "python3", "python"].filter(Boolean);
    let ran = false;
    for (const bin of bins) {
      try {
        ingestGate(execFileSync(bin, ["-m", "tools.tiktok_insights.gate", path.resolve(dir)], { encoding: "utf8", cwd: root }));
        ran = true;
        break;
      } catch (e) {
        if (e && e.status === 1) { ingestGate((e.stdout || "") + "\n" + (e.stderr || "")); ran = true; break; }
        if (e && e.code === "ENOENT") continue;
      }
    }
    if (!ran) warns.push("retenção: gate não rodou (python ausente ou módulo indisponível)");
  }
}
if (auraMusicOnly) {
  if (auraErrors.length) for (const e of auraErrors) errs.push(e);
  else ok.push("Aura Drop somente música, cortes e efeitos na batida e texto adaptado");
} else {
chk(["padrao-v1", "padrao-v2", "padrao-v3"].includes(d.sfxProfile), `sfxProfile = padrao-v1, padrao-v2 ou padrao-v3 (tem ${d.sfxProfile})`);
// SFX v3 — densidade (14/12/2026): no formato 3D o perfil padrao-v3 é OBRIGATÓRIO (SFX_STANDARD.md › SFX v3)
if (isNew) chk(d.sfxProfile === "padrao-v3", `sfxProfile = padrao-v3 no formato 3d-explainer (tem ${d.sfxProfile})`);
// Som v2 (14/12/2026): timeline colocada + gate de escuta aprovado (SFX_STANDARD.md › SFX v2)
chk(pc.sfxTimelinePlaced === true || d.sfxTimelinePlaced === true, "sfxTimelinePlaced = true (efeitos colocados pela timeline, 0 frames de erro)");
}
chk(pc.audioQaPassed === true || d.audioQaPassed === true, "audioQaPassed = true");
{
  const rp = d.audioQaReport || d.audio?.qaReport;
  const rpPath = rp ? (path.isAbsolute(rp) ? rp : path.join(dir, rp)) : null;
  const rex = !!rpPath && fs.existsSync(rpPath); chk(rex, "audioQaReport aponta para um report.json existente" + (rp ? " (" + rp + ")" : ""));
  if (rex) { let rep = null; try { rep = JSON.parse(fs.readFileSync(rpPath, "utf8")); } catch {} chk(rep && rep.passed === true, "audio-qa report.json com passed = true"); }
}

if (auraMusicOnly) {
  const rp = d.audioQaReport || d.audio?.qaReport;
  if (rp) {
    let report = null;
    try { report = JSON.parse(fs.readFileSync(path.isAbsolute(rp) ? rp : path.join(dir, rp), "utf8")); } catch {}
    chk(report?.profile === "music-only" && report?.passed === true, "audio-qa rodou e passou no perfil music-only (Aura Drop somente música)");
  }
}
if (d.sfxProfile === "padrao-v3") {
  // Cada movimento/aparição visual tem o SEU efeito no frame exato; a prova é o plano (sfx-place.py v3) + o scan do vídeo (audio-qa.py v3)
  const rd = (p) => { try { return JSON.parse(fs.readFileSync(path.isAbsolute(p) ? p : path.join(dir, p), "utf8")); } catch { return null; } };
  const planRel = d.sfxPlan || d.audio?.plan; const plan = planRel ? rd(planRel) : null;
  chk(!!plan, "sfxPlan aponta para o plan.json do sfx-place.py v3" + (planRel ? " (" + planRel + ")" : " (campo 'sfxPlan' ausente)"));
  if (plan) {
    const P = { early: 0.2, late: 0.1, max10: 24, minPer10: 4, gap: 3.5 };
    chk(plan.profile === "padrao-v3", "plan.json com profile = padrao-v3");
    chk(Array.isArray(plan.errors) && plan.errors.length === 0, "plan.json sem erros do sfx-place" + (plan.errors?.length ? ": " + plan.errors.slice(0, 3).join(" | ") : ""));
    const vis = plan.coverage?.coverage || []; const cues = plan.cues || [];
    chk(vis.length >= 1, `plan.coverage lista os eventos visuais (${vis.length})`);
    // recontagem independente (casamento 1 para 1, janela -0,20…+0,10 s)
    const used = new Set(); let miss = [];
    for (const v of [...vis].sort((a, b) => a.t - b.t)) {
      let best = null;
      for (const c of cues) { if (used.has(c) || (c.train && (c.trainIdx || 0) > 0)) continue; const dt = c.t - v.t; if (dt >= -P.early - 1e-6 && dt <= P.late + 1e-6 && (!best || Math.abs(dt) < Math.abs(best.t - v.t))) best = c; }
      if (best) used.add(best); else miss.push(v);
    }
    chk(miss.length === 0, "todo evento visual tem efeito (" + (vis.length - miss.length) + "/" + vis.length + ")" + (miss.length ? ": faltam " + miss.slice(0, 5).map((m) => m.t.toFixed(2) + "s " + m.type).join(", ") : ""));
    const tlj = rd(path.resolve(path.dirname(path.resolve(dir, planRel)), "timeline.json")); const durS = tlj?.duration || null;
    const dist = cues.filter((c) => !(c.train && (c.trainIdx || 0) > 0)).sort((a, b) => a.t - b.t);
    const worst = Math.max(0, ...dist.map((c) => dist.filter((k) => k.t >= c.t && k.t < c.t + 10).length));
    chk(worst <= P.max10, `densidade v3 ≤ ${P.max10} efeitos distintos por 10 s (pico ${worst})`);
    if (durS) {
      chk(dist.length / durS * 10 >= P.minPer10, `densidade média ≥ ${P.minPer10} efeitos/10 s (${(dist.length / durS * 10).toFixed(1)})`);
      const marks = [0, ...cues.map((c) => c.t), ...cues.filter((c) => c.loopSec).map((c) => c.t + c.loopSec)].sort((a, b) => a - b); let gmax = 0;
      marks.forEach((m, i) => { const nx = i + 1 < marks.length ? marks[i + 1] : durS; if (m < durS - 1) gmax = Math.max(gmax, nx - m); });
      chk(gmax <= P.gap, `nenhum trecho > ${P.gap} s sem efeito (maior: ${gmax.toFixed(1)} s)`);
    } else chk(false, "timeline.json (duration) ao lado do plan.json para checar densidade média e trechos sem efeito");
  }
  const rp3 = d.audioQaReport || d.audio?.qaReport; const rep3 = rp3 ? (() => { try { return JSON.parse(fs.readFileSync(path.isAbsolute(rp3) ? rp3 : path.join(dir, rp3), "utf8")); } catch { return null; } })() : null;
  if (rep3) {
    chk(rep3.profile === "padrao-v3", "audio-qa rodou com o plano padrao-v3");
    chk(rep3.coverage?.motionEvents >= 1 && !!rep3.coverage?.motionSource, "audio-qa varreu o vídeo atrás de movimento (motion-scan: " + (rep3.coverage?.motionEvents ?? 0) + " eventos)");
    chk(rep3.coverage?.missing === 0, "audio-qa: 0 movimentos/eventos visuais sem efeito (faltam " + (rep3.coverage?.missing ?? "?") + ")");
  }
}
const probe = (f, args) => {
  try { return execFileSync("ffprobe", ["-v", "error", ...args, f], { stdio: ["ignore", "pipe", "pipe"] }).toString().trim(); }
  catch { return null; }
};
const webMax = (isNew ? 8 : 10) * 1024 * 1024;
for (const [key, f, max] of [["video", "video.mp4", null], ["videoWeb", "video-web.mp4", webMax]]) {
  const p = path.join(dir, f); const ex = fs.existsSync(p); chk(ex, `${f} existe`); if (!ex) continue;
  const sz = fs.statSync(p).size; if (max) chk(sz <= max, `${f} ≤ ${max / 1048576} MB (${(sz / 1048576).toFixed(1)} MB)`);
  const v = probe(p, ["-select_streams", "v:0", "-show_entries", "stream=codec_name,profile,pix_fmt,width,height", "-of", "csv=p=0"]);
  chk(v !== null && /^h264,High,1080,1920,yuv420p/.test(v), `${f} H.264 High 1080x1920 yuv420p (${v ?? "ffprobe ausente ou falhou"})`);
  const a = probe(p, ["-select_streams", "a:0", "-show_entries", "stream=codec_name", "-of", "csv=p=0"]);
  chk(a === "aac", `${f} áudio AAC${a === null ? " (ffprobe ausente ou falhou)" : ""}`);
  const durRaw = probe(p, ["-show_entries", "format=duration", "-of", "csv=p=0"]);
  const dur = durRaw !== null ? parseFloat(durRaw) : NaN;
  const durTxt = Number.isFinite(dur) ? `${dur.toFixed(1)} s` : "ffprobe ausente ou falhou";
  if (isNew && ftValid) chk(Number.isFinite(dur) && dur >= 25 && dur <= 90 && Math.abs(dur - ft.durationS) <= 1.0, f + " duração da referência " + ft.durationS + " s (" + durTxt + ")");
  else if (isNew && isAuraDrop) chk(Number.isFinite(dur) && dur >= 15 && dur <= 90, `${f} 15–90 s no formato Aura Drop (${durTxt})`);
  else if (isNew && dropFormat) chk(Number.isFinite(dur) && dur >= 25 && dur <= 90, `${f} 25–90 s no formato drop/surpresa (${durTxt})`);
  else if (isNew && clayStory) chk(Number.isFinite(dur) && dur >= 25 && dur <= 90, `${f} 25–90 s, alvo 45–60 s (${durTxt})`);
  else if (isNew) chk(Number.isFinite(dur) && dur >= 45 && dur <= 60.5, `${f} 45–60 s (${durTxt})`); else chk(Number.isFinite(dur) && dur >= 30 && dur <= 45.5, `${f} 30–45 s (${durTxt})`);
  const head = fs.readFileSync(p).subarray(0, 4096).toString("latin1"); const mo = head.indexOf("moov"), md = head.indexOf("mdat");
  chk(mo >= 0 && (md < 0 || mo < md), `${f} faststart (moov antes de mdat)`);
}
const cv = path.join(dir, "cover.jpg"); const cex = fs.existsSync(cv); chk(cex, "cover.jpg existe");
if (cex) {
  chk(fs.statSync(cv).size <= 300 * 1024, "cover.jpg ≤ 300 KB");
  const cvDim = probe(cv, ["-show_entries", "stream=width,height", "-of", "csv=p=0"]);
  chk(cvDim === "1080,1920", `cover.jpg 1080x1920${cvDim === null ? " (ffprobe ausente ou falhou)" : ""}`);
}
{
  const created = String(d.createdAt || "");
  const slug = d.slug || path.basename(path.resolve(dir));
  let legacy = false;
  const root = repoRoot(dir);
  if (root) {
    try {
      const txt = fs.readFileSync(path.join(root, "deliveries", "LEGACY_SLUGS.txt"), "utf8");
      legacy = txt.split(/\r?\n/).map((l) => l.trim()).includes(slug);
    } catch {}
  }
  const strictNew = !legacy && created >= "2026-12-20";
  if (strictNew) {
    const blob = `${d.caption || ""} ${d.script || ""} ${JSON.stringify(d.searchTermEvidence || {})}`.toLowerCase();
    chk(!/eu sei que voc[eê]/.test(blob), "entrega nova sem gancho fixo 'Eu sei que você...'");
    chk(!/creator search insights/.test(blob), "entrega nova sem Creator Search Insights");
    chk(s(d.coverNotes) && String(d.coverNotes).trim().length >= 24, "coverNotes descreve a capa dedicada (docs/CAPA_PADRAO.md)");
  }
  if (root) {
    const bins = [process.env.PYTHON, "python3", "python"].filter(Boolean);
    for (const bin of bins) {
      try {
        execFileSync(bin, [path.join(root, "tools", "validate-cover.py"), path.resolve(dir)], { encoding: "utf8", cwd: root });
        ok.push("validate-cover.py passou");
        break;
      } catch (e) {
        if (e && e.status === 1) {
          String(e.stdout || "").split(/\r?\n/).forEach((line) => { if (line.startsWith("FALHA ")) errs.push(line.slice(6)); });
          break;
        }
        if (e && e.code === "ENOENT") continue;
      }
    }
  }
}
for (const m of ok) console.log("ok    " + m);
for (const m of warns) console.log("AVISO " + m);
for (const m of errs) console.log("FALHA " + m);
console.log(errs.length ? `\n${errs.length} regra(s) violada(s)` : `\nPASSOU: ${ok.length} regras`);
process.exit(errs.length ? 1 : 0);
