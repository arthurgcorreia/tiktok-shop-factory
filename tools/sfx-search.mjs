#!/usr/bin/env node
// sfx-search.mjs — busca e baixa efeitos no Openverse (api.openverse.org, sem chave) SÓ com licença segura p/ uso comercial,
// normaliza (corta silêncio, -18 LUFS, pico <= -1,5 dBTP, 48 kHz WAV 16-bit + MP3 192k) e registra no sound-library/manifest.json.
//
// Uso:
//   node tools/sfx-search.mjs search "<busca>" [--license cc0,pdm,by] [--min 0.15] [--max 3] [--n 15]
//   node tools/sfx-search.mjs add <openverse-id> --category <pasta> --name <nome-sem-ext> [--insertion "..."] [--level -12] [--note "..."]
//   node tools/sfx-search.mjs manifest-md        (regera a seção Openverse do MANIFEST.md)
//
// Regras (SFX_STANDARD.md v2): biblioteca primeiro; Openverse só com cc0 / pdm / by (by = atribuição registrada);
// nada de NC, ND nem SA. Arquivos adicionados entram como "candidato-v2" (não viram padrão sozinhos).
// Limite anônimo do Openverse: 100 req/min, 1000 req/dia (headers x-ratelimit-*). Downloads = prévias HQ do Freesound (MP3).
import fs from "node:fs"; import path from "node:path"; import { execFileSync, spawnSync } from "node:child_process";

import { fileURLToPath } from "node:url";
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const LIB = process.env.TSF_SOUND_LIBRARY || path.join(ROOT, "assets", "sound-library");
const MAN = path.join(LIB, "manifest.json");
const API = "https://api.openverse.org/v1/audio/";
const SAFE = new Set(["cc0", "pdm", "by"]);
const LIC = {
  cc0: ["Creative Commons 0 (domínio público) — uso comercial sem atribuição", "https://creativecommons.org/publicdomain/zero/1.0/"],
  pdm: ["Public Domain Mark — domínio público, uso comercial sem atribuição", "https://creativecommons.org/publicdomain/mark/1.0/"],
  by: ["Creative Commons BY — uso comercial permitido COM atribuição (ver campo attribution)", "https://creativecommons.org/licenses/by/4.0/"],
};
const UA = { "User-Agent": "faro-de-produtos-sfx/2.0 (pipeline pessoal)" };
const BT = "\x60";

const args = process.argv.slice(2); const cmd = args[0];
const opt = (k, d) => { const i = args.indexOf("--" + k); return i >= 0 ? args[i + 1] : d; };
const pos = args.filter((a, i) => !a.startsWith("--") && !(i > 0 && args[i - 1].startsWith("--")));

async function api(params) {
  const u = API + "?" + new URLSearchParams(params);
  for (let a = 0; a < 4; a++) {
    const r = await fetch(u, { headers: UA });
    if (r.status === 429) { await new Promise((s) => setTimeout(s, 15000 * (a + 1))); continue; }
    if (!r.ok) throw new Error("Openverse HTTP " + r.status + " " + u);
    return r.json();
  }
  throw new Error("Openverse: limite de requisições (anon: 100/min, 1000/dia)");
}
export async function search(q, { license = "cc0,pdm,by", min = 0.15, max = 3, n = 15 } = {}) {
  const lic = license.split(",").filter((l) => SAFE.has(l));
  const j = await api({ q, license: lic.join(","), page_size: "20", mature: "false" });
  return (j.results || [])
    .filter((x) => SAFE.has(x.license) && x.duration && x.duration / 1000 >= min && x.duration / 1000 <= max && x.url)
    .slice(0, n);
}
async function byId(id) {
  const r = await fetch(API + id + "/", { headers: UA }); if (!r.ok) throw new Error("Openverse id " + id + " HTTP " + r.status);
  return r.json();
}
const sh = (bin, a) => execFileSync(bin, a, { stdio: ["ignore", "pipe", "pipe"], maxBuffer: 64 << 20 }).toString();
function ln(f) {
  const p = spawnSync("ffmpeg", ["-nostdin", "-hide_banner", "-nostats", "-i", f, "-af", "apad=whole_dur=3,loudnorm=I=-18:TP=-1.5:print_format=json", "-f", "null", "-"], { encoding: "utf8" });
  const m = p.stderr.match(/\{[\s\S]*?\}/g); return m ? JSON.parse(m[m.length - 1]) : null;
}
function peakDb(f) {
  const p = spawnSync("ffmpeg", ["-nostdin", "-hide_banner", "-nostats", "-i", f, "-af", "volumedetect", "-f", "null", "-"], { encoding: "utf8" });
  const m = p.stderr.match(/max_volume:\s*(-?[\d.]+) dB/); return m ? parseFloat(m[1]) : 0;
}
export function normalize(src, outBase) {
  const tmp = outBase + ".trim.wav";
  sh("ffmpeg", ["-nostdin", "-y", "-v", "error", "-i", src, "-af",
    "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.005,areverse,silenceremove=start_periods=1:start_threshold=-55dB:start_silence=0.02,areverse",
    "-ar", "48000", "-ac", "2", tmp]);
  const m = ln(tmp); const ii = m ? parseFloat(m.input_i) : NaN;
  // ganho linear até -18 LUFS; clipes curtíssimos sem LUFS integrado válido -> pico a -3 dBFS
  const gain = Number.isFinite(ii) && ii > -60 ? -18 - ii : -3 - peakDb(tmp);
  sh("ffmpeg", ["-nostdin", "-y", "-v", "error", "-i", tmp, "-af", "volume=" + gain.toFixed(2) + "dB,alimiter=limit=0.84:level=false:attack=1:release=30", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", outBase + ".wav"]);
  sh("ffmpeg", ["-nostdin", "-y", "-v", "error", "-i", outBase + ".wav", "-c:a", "libmp3lame", "-b:a", "192k", outBase + ".mp3"]);
  fs.unlinkSync(tmp);
  const dur = parseFloat(sh("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", outBase + ".wav"]));
  const after = ln(outBase + ".wav");
  return { durationSec: +dur.toFixed(2), lufs: after ? +parseFloat(after.input_i).toFixed(1) : null, truePeak: after ? +parseFloat(after.input_tp).toFixed(1) : null };
}
const loadMan = () => JSON.parse(fs.readFileSync(MAN, "utf8"));
const saveMan = (m) => fs.writeFileSync(MAN, JSON.stringify(m, null, 2) + "\n");
function attribution(x) {
  return x.attribution || ('"' + x.title + '" by ' + (x.creator || "?") + " (" + x.foreign_landing_url + "), CC " + x.license.toUpperCase() + " " + (x.license_version || ""));
}
export async function add(id, { category, name, insertion, level, note }) {
  if (!category || !name) throw new Error("--category e --name são obrigatórios");
  const x = await byId(id);
  if (!SAFE.has(x.license)) throw new Error("licença não segura p/ uso comercial: " + x.license + " — recusado");
  const man = loadMan();
  if (man.files.some((f) => f.openverseId === id)) { console.log("já está na biblioteca: " + id); return; }
  const dir = path.join(LIB, category); fs.mkdirSync(dir, { recursive: true });
  const raw = path.join(LIB, "_build", "raw", "openverse-" + id + "." + (x.filetype || "mp3"));
  fs.mkdirSync(path.dirname(raw), { recursive: true });
  const r = await fetch(x.url, { headers: UA }); if (!r.ok) throw new Error("download HTTP " + r.status + " " + x.url);
  fs.writeFileSync(raw, Buffer.from(await r.arrayBuffer()));
  const meta = normalize(raw, path.join(dir, name));
  const [license, licenseUrl] = LIC[x.license];
  const entry = {
    category, default: false, profile: "candidato-v2", addedBy: "tools/sfx-search.mjs", addedAt: new Date().toISOString().slice(0, 10),
    file: category + "/" + name + ".wav", mp3: category + "/" + name + ".mp3", title: x.title, durationSec: meta.durationSec,
    normalizedLufs: meta.lufs, truePeakDb: meta.truePeak,
    insertion: insertion || "", levelDbUnderVoice: level != null ? Number(level) : null,
    sourcePack: "Openverse → " + (x.source || x.provider), sourceUrl: x.foreign_landing_url, downloadUrl: x.url, openverseId: id,
    creator: x.creator, license, licenseCode: x.license + (x.license_version ? " " + x.license_version : ""), licenseUrl: x.license_url || licenseUrl,
    attribution: x.license === "by" ? attribution(x) : null, attributionRequired: x.license === "by", note: note || "",
  };
  man.files.push(entry);
  if (!man.packs.some((p) => p.name === "Openverse (cc0/pdm/by)")) man.packs.push({ name: "Openverse (cc0/pdm/by)", url: "https://openverse.org/", api: API, license: "por arquivo: só CC0, PDM ou CC BY (atribuição registrada em attribution)", licenseUrl: "https://creativecommons.org/about/cclicenses/" });
  saveMan(man); writeMd(man);
  console.log("adicionado " + entry.file + " (" + meta.durationSec + " s, " + meta.lufs + " LUFS, " + entry.licenseCode + ")");
  return entry;
}
const START = "<!-- openverse-candidatos:start -->", END = "<!-- openverse-candidatos:end -->";
export function writeMd(man = loadMan()) {
  const md = path.join(LIB, "MANIFEST.md"); let s = fs.readFileSync(md, "utf8");
  const rows = man.files.filter((f) => f.addedBy === "tools/sfx-search.mjs").map((f) =>
    "| " + [BT + f.file + BT + " (+ .mp3)", f.category, f.profile + (f.default ? " **(padrão)**" : ""), String(f.title).replace(/\|/g, "/"), f.durationSec + " s", f.insertion || "-", f.sourceUrl, f.licenseCode, f.attribution ? f.attribution.replace(/\|/g, "/") : "não exigida", f.note || ""].join(" | ") + " |");
  const block = START + "\n## Candidatos v2 (Openverse, adicionados por " + BT + "tools/sfx-search.mjs" + BT + ")\n\n" +
    "Só licenças seguras para uso comercial: CC0, PDM ou CC BY (atribuição na tabela; se um arquivo BY entrar num vídeo, o crédito vai para " + BT + "deliverable.json > audio.attributions" + BT + "). " +
    "Candidatos NÃO substituem o " + BT + "padrao-v1" + BT + " sozinhos: só viram padrão se marcados em " + BT + "SFX_STANDARD.md" + BT + ".\n\n" +
    "| Arquivo | Categoria | Perfil | Título original | Duração | Uso | Fonte | Licença | Atribuição | Nota |\n|---|---|---|---|---|---|---|---|---|---|\n" + rows.join("\n") + "\n" + END;
  s = s.includes(START) ? s.replace(new RegExp(START + "[\\s\\S]*?" + END), () => block) : s.trimEnd() + "\n\n" + block + "\n";
  fs.writeFileSync(md, s);
}
async function main() {
  if (cmd === "search") {
    const res = await search(pos[1], { license: opt("license"), min: +opt("min", 0.15), max: +opt("max", 3), n: +opt("n", 15) });
    for (const x of res) console.log([x.id, x.license, (x.duration / 1000).toFixed(2) + "s", x.source, JSON.stringify(x.title), x.creator, x.foreign_landing_url].join("\t"));
    if (!res.length) console.log("nenhum resultado com licença segura");
  } else if (cmd === "add") {
    await add(pos[1], { category: opt("category"), name: opt("name"), insertion: opt("insertion"), level: opt("level"), note: opt("note") });
  } else if (cmd === "renormalize") {
    // refaz a normalização dos candidatos a partir do bruto em _build/raw (não toca no padrao-v1)
    const man = loadMan();
    for (const f of man.files.filter((x) => x.addedBy === "tools/sfx-search.mjs")) {
      const raw = fs.readdirSync(path.join(LIB, "_build", "raw")).find((n) => n.startsWith("openverse-" + f.openverseId));
      if (!raw) { console.log("sem bruto: " + f.file); continue; }
      const meta = normalize(path.join(LIB, "_build", "raw", raw), path.join(LIB, f.file.replace(/\.wav$/, "")));
      Object.assign(f, { durationSec: meta.durationSec, normalizedLufs: meta.lufs, truePeakDb: meta.truePeak });
      console.log(f.file + "\t" + meta.durationSec + " s\t" + meta.lufs + " LUFS\t" + meta.truePeak + " dBTP");
    }
    saveMan(man); writeMd(man);
  } else if (cmd === "manifest-md") { writeMd(); console.log("MANIFEST.md atualizado"); }
  else { console.log(fs.readFileSync(new URL(import.meta.url)).toString().split("\n").slice(1, 12).join("\n")); process.exit(2); }
}
if (import.meta.url === "file://" + process.argv[1]) main().catch((e) => { console.error("ERRO: " + e.message); process.exit(1); });
