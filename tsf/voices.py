"""Catálogo curado de vozes pt-BR (narrador Will + elenco secundário) e guia ElevenLabs Web."""
import re
import unicodedata

NARRATOR = {
    "role": "narrator",
    "shortName": "Will",
    "voiceName": "Will - Deep, Smooth and Affectionate (Corpo em Jogo)",
    "libraryName": "Will - Deep, Smooth and Affectionate",
    "voiceId": "CstacWqMhJQlnfLPxRG4",
    "gender": "male",
    "age": "middle_aged",
    "style": "envolvente, narrativa, calorosa (#1 pt-BR masc., 1,05 bi chars/ano)",
    "whenToUse": "Narrador padrão quando a referência não pede outra voz. Desde 28/12/2026 o elenco segue a referência (1, 2 ou 3 vozes).",
}

SECONDARY_CAST = {
    "colega_zoeiro": {
        "role": "colega_zoeiro",
        "voiceId": "tS45q0QcrDHqHoaWdCDR",
        "voiceName": "Lax",
        "libraryName": "Lax - Funny, Sarcastic and Smooth",
        "gender": "male",
        "age": "young",
        "style": "engraçado, sarcástico, casual (356M chars/ano, 283k adições)",
        "whenToUse": "Amigo ou colega tirando sarro, provocação, piada ou comentário ácido (ex.: menino que zoa o Beto na escola).",
    },
    "jovem_masculino": {
        "role": "jovem_masculino",
        "voiceId": "2CECaLAGTS5NRGxgbcxr",
        "voiceName": "Davi Andrei",
        "libraryName": "Davi Andrei",
        "gender": "male",
        "age": "young",
        "style": "natural, cotidiano, ~20 anos (226M chars/ano)",
        "whenToUse": "Protagonista masculino falando na 1ª pessoa, amigo conversando, dúvida real do dia a dia.",
    },
    "jovem_descontraido": {
        "role": "jovem_descontraido",
        "voiceId": "E9a8LlXPNWtyvvSoZzrb",
        "voiceName": "Talis - Natural, Descontraído, Real",
        "libraryName": "Talis - Natural, Descontraído, Real",
        "gender": "male",
        "age": "young",
        "style": "espontâneo, rápido, casual",
        "whenToUse": "Segundo jovem masculino em conversa rápida e informal entre amigos.",
    },
    "animacao_energetico": {
        "role": "animacao_energetico",
        "voiceId": "FOhTvAmqIK234DPck9zT",
        "voiceName": "Luciano - Energetic & Dynamic (Gudi)",
        "libraryName": "Luciano - Energetic & Dynamic (Gudi)",
        "gender": "male",
        "age": "young",
        "style": "vibrante, dinâmico, feito para animação",
        "whenToUse": "Personagem 2D/3D super empolgado, surpresa ou reação exagerada.",
    },
    "jovem_feminina": {
        "role": "jovem_feminina",
        "voiceId": "GDzHdQOi6jjf8zaXhCYD",
        "voiceName": "Raquel - For Conversational",
        "libraryName": "Raquel - Expressive and Energetic",
        "gender": "female",
        "age": "young",
        "style": "expressiva, energética, natural (977M chars/ano, 126k adições)",
        "whenToUse": "Protagonista feminina, amiga, namorada, esposa ou colega reagindo/conversando.",
    },
    "feminina_vendas": {
        "role": "feminina_vendas",
        "voiceId": "ohZOfA9iwlZ5nOsoY7LB",
        "voiceName": "Roberta (Gudi)",
        "libraryName": "Roberta - Casual, Engaging and Clear",
        "gender": "female",
        "age": "young",
        "style": "social media, clara, persuasiva (662M chars/ano)",
        "whenToUse": "Segunda voz feminina, amiga recomendando o produto ou reação natural de alívio/descoberta.",
    },
    "feminina_suave": {
        "role": "feminina_suave",
        "voiceId": "RGymW84CSmfVugnA5tvA",
        "voiceName": "Roberta Smooth",
        "libraryName": "Roberta - Smooth and Confident",
        "gender": "female",
        "age": "young",
        "style": "suave, confiante, natural (947M chars/ano, 203k adições)",
        "whenToUse": "Personagem feminina calma, conversa íntima ou comentário acolhedor.",
    },
    "feminina_vibrante": {
        "role": "feminina_vibrante",
        "voiceId": "r2fkFV8WAqXq2AqBpgJT",
        "voiceName": "Amandoca",
        "libraryName": "Amandoca - Fun, Breathy and Vibrant",
        "gender": "female",
        "age": "middle_aged",
        "style": "divertida, vibrante, comunicativa (1,66 bi chars/ano)",
        "whenToUse": "Mãe, tia ou amiga bem expressiva/engraçada com comentário forte.",
    },
    "especialista_masc": {
        "role": "especialista_masc",
        "voiceId": "czvzJwIVS2asEKnthV40",
        "voiceName": "Daniel",
        "libraryName": "Daniel",
        "gender": "male",
        "age": "middle_aged",
        "style": "confiante, claro, acolhedor",
        "whenToUse": "Médico, dentista, treinador, pai ou especialista dando explicação curta.",
    },
    "senior_masc": {
        "role": "senior_masc",
        "voiceId": "rnJZLKxtlBZt77uIED10",
        "voiceName": "Sergio - Deep, Resonant and Clear (Gudi)",
        "libraryName": "Sergio - Deep, Resonant and Clear (Gudi)",
        "gender": "male",
        "age": "old",
        "style": "grave, imponente, claro",
        "whenToUse": "Personagem sênior sério, avô firme ou autoridade clássica.",
    },
    "humor_idoso": {
        "role": "humor_idoso",
        "voiceId": "RGbeQtiShYRDVCrd9b9w",
        "voiceName": "Sergio - Friendly and Encouraging (Gudi)",
        "libraryName": "Sergio - Friendly and Encouraging (Gudi)",
        "gender": "male",
        "age": "old",
        "style": "idoso bem-humorado/rabugento, animação",
        "whenToUse": "Avô ou senhor em cena cômica/animada.",
    },
    "senior_fem": {
        "role": "senior_fem",
        "voiceId": "fs3nd19KF2GO2hLTzkBm",
        "voiceName": "Lucinda - Earthy and Wise",
        "libraryName": "Lucinda - Earthy and Wise",
        "gender": "female",
        "age": "old",
        "style": "madura, sábia, autêntica",
        "whenToUse": "Avó ou senhora sábia dando conselho/reação.",
    },
}

REJECTED_VOICE_IDS = {
    "33B4UnXyTNbgLmdEDh5P",  # Keren
    "36rVQA1AOIPwpA3Hg1tC",  # Matheus
    "rpNe0HOx7heUulPiOEaG",  # Diego
    "Qrdut83w0Cr152Yb4Xn3",  # Paulo
    "o1OFbwdvCgUIEgO4HfqF",  # Paulo - Social media
    "7lu3ze7orhWaNeSPowWx",  # Lucas
    "SVgp5d1fyFQRW1eQbwkq",  # Lucas - Informative
    "TKhYICZ7DQCllNhOa4DT",  # Lucas - Laid-back
    "GIuLCSVfgJaUuh7hYOY8",  # Lucas - Deep
    "4za2kOXGgUd57HRSQ1fn",  # Lendário
}

REJECTED_VOICE_LABELS = [
    "Keren",
    "Matheus",
    "Diego",
    "Paulo Radames",
    "Lucas",
    "Lendário",
]

# Word boundaries evitam falso positivo em "Luciano" e "Lucinda" por causa de "Lucas".
REJECTED_VOICE_NAME_RE = re.compile(r"\b(keren|matheus|diego|paulo\s+radames|lucas|lendario)\b")

_NARRATOR_KEYS = {"narrator", "narrador", "will"}


def _norm_text(value):
    s = unicodedata.normalize("NFD", str(value or "").lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", s).strip()


def _safe_slug_part(value):
    s = _norm_text(value)
    s = re.sub(r"[^a-z0-9]+", "_", s).strip("_")
    return s or "voz"


def is_rejected_voice(voice_id=None, voice_name=None):
    vid = str(voice_id or "").strip()
    if vid and vid in REJECTED_VOICE_IDS:
        return True, "voiceId rejeitado (%s)" % vid
    nm = _norm_text(voice_name)
    if nm:
        m = REJECTED_VOICE_NAME_RE.search(nm)
        if m:
            return True, "nome de voz rejeitado (%s)" % m.group(1)
    return False, ""


def is_narrator_role(speaker=None, role=None):
    return _norm_text(role) in _NARRATOR_KEYS or _norm_text(speaker) in _NARRATOR_KEYS


def resolve_segment_voice(seg, allow_alt_narrator=False):
    if not isinstance(seg, dict):
        raise ValueError("segmento de voz deve ser um objeto JSON")
    speaker = str(seg.get("speaker") or "").strip()
    if not speaker:
        raise ValueError("segmento de voz sem campo 'speaker'")
    text = str(seg.get("text") or "").strip()
    if not text:
        raise ValueError("segmento de '%s' sem campo 'text'" % speaker)

    role_raw = str(seg.get("role") or "").strip()
    role = role_raw.lower() if role_raw else ""
    vid = str(seg.get("voiceId") or "").strip()
    vname = str(seg.get("voiceName") or "").strip()
    lib_name = str(seg.get("libraryName") or "").strip()

    if role and role not in _NARRATOR_KEYS and role not in SECONDARY_CAST and not vid:
        raise ValueError(
            "role desconhecido '%s' em '%s' (use narrator ou um dos papéis de 'factory voices': %s)"
            % (role_raw, speaker, ", ".join(SECONDARY_CAST))
        )

    rej, reason = is_rejected_voice(voice_id=vid, voice_name=vname)
    if rej:
        raise ValueError("voz proibida no segmento de '%s': %s" % (speaker, reason))

    is_narr = is_narrator_role(speaker=speaker, role=role)
    if is_narr:
        if vid and vid != NARRATOR["voiceId"]:
            if not allow_alt_narrator:
                raise ValueError(
                    "narrador '%s' deve usar sempre Will (%s), não %s" % (speaker, NARRATOR["voiceId"], vid)
                )
            if not vname:
                raise ValueError("narrador '%s' com voiceId '%s' precisa de 'voiceName'" % (speaker, vid))
            lib_name = lib_name or vname
            role = "narrator"
        else:
            vid = NARRATOR["voiceId"]
            vname = NARRATOR["voiceName"]
            lib_name = NARRATOR["libraryName"]
            role = "narrator"
    elif role in SECONDARY_CAST:
        entry = SECONDARY_CAST[role]
        if vid and vid != entry["voiceId"]:
            # Permite customização explícita apenas se não for rejeitada e tiver voiceName
            rej_c, reason_c = is_rejected_voice(voice_id=vid, voice_name=vname)
            if rej_c:
                raise ValueError("voz proibida no segmento de '%s': %s" % (speaker, reason_c))
            if not vname:
                raise ValueError(
                    "segmento de '%s' trocou voiceId de '%s' (%s -> %s) sem informar voiceName"
                    % (speaker, role, entry["voiceId"], vid)
                )
            lib_name = lib_name or vname
        else:
            vid = entry["voiceId"]
            vname = entry["voiceName"]
            lib_name = entry["libraryName"]
    else:
        if not vid:
            raise ValueError(
                "personagem secundário '%s' precisa de um 'role' do catálogo (%s) ou de 'voiceId' + 'voiceName'"
                % (speaker, ", ".join(SECONDARY_CAST))
            )
        if not vname:
            raise ValueError("personagem secundário '%s' com voiceId '%s' precisa de 'voiceName'" % (speaker, vid))
        lib_name = lib_name or vname
        role = role or "custom"

    out = {
        "speaker": speaker,
        "role": role,
        "voiceId": vid,
        "voiceName": vname,
        "libraryName": lib_name,
        "text": text,
        "isNarrator": is_narr,
    }
    if seg.get("pauseAfterMs") is not None:
        out["pauseAfterMs"] = int(seg["pauseAfterMs"])
    return out


def catalog_entries():
    return [dict(NARRATOR)] + [dict(v) for v in SECONDARY_CAST.values()]


def format_catalog_table():
    lines = [
        "=== Catálogo curado de vozes pt-BR (ElevenLabs eleven_v4) ===",
        "",
        "NARRADOR PRINCIPAL (obrigatório):",
        "  %-20s | %-20s | %s" % (NARRATOR["role"], NARRATOR["voiceId"], NARRATOR["voiceName"]),
        "  Uso: %s" % NARRATOR["whenToUse"],
        "",
        "ELENCO SECUNDÁRIO (usar quando houver mais de 1 personagem falando):",
        "  %-20s | %-20s | %-42s | %s" % ("role", "voiceId", "Nome na ElevenLabs Web", "Quando usar"),
        "  " + "-" * 120,
    ]
    for entry in SECONDARY_CAST.values():
        lines.append(
            "  %-20s | %-20s | %-42s | %s"
            % (entry["role"], entry["voiceId"], entry["voiceName"], entry["whenToUse"])
        )
    lines.extend([
        "",
        "VOZES REJEITADAS (proibidas como narrador ou voz secundária):",
        "  " + ", ".join(REJECTED_VOICE_LABELS),
    ])
    return "\n".join(lines)


def _format_lang_label(language):
    low = str(language or "pt").strip().lower()
    if low in ("pt", "pt-br", "portuguese", "portugues", "português"):
        return "Portuguese"
    return str(language)


def _format_model_label(model):
    m = str(model or "eleven_v4").strip()
    if m == "eleven_v4":
        return "Eleven v4"
    if m == "eleven_v3":
        return "Eleven v3"
    return m


def format_manual_tts_guide(script, model="eleven_v4", language="pt"):
    model_lbl = _format_model_label(model)
    lang_lbl = _format_lang_label(language)
    raw_segs = (script or {}).get("voiceSegments")

    lines = [
        "# Guia de geração manual — ElevenLabs Text-to-Speech Web",
        "",
        "## Configurações fixas (painel direito)",
        "- **Model:** %s" % model_lbl,
        "- **Language:** %s" % lang_lbl,
        "- **Sliders (Speed, Stability, Similarity, Style, Speaker boost):** padrão (`Reset values`, Speed `1.0`)",
        "- **Output Format:** `MP3 44.1 kHz (128kbps)` (ou superior/WAV)",
        "",
    ]

    if not raw_segs:
        lines.extend([
            "## Voz única (narrador)",
            "- **Voice:** `%s` (`%s`)" % (NARRATOR["voiceName"], NARRATOR["voiceId"]),
            "- **Arquivo sugerido:** `01_narrador.mp3`",
            "",
            "```text",
            str((script or {}).get("voiceText") or "").strip(),
            "```",
            "",
        ])
        return "\n".join(lines)

    resolved = [resolve_segment_voice(seg) for seg in raw_segs]
    by_voice = []
    voice_idx = {}
    for idx, seg in enumerate(resolved, 1):
        vid = seg["voiceId"]
        fname = "%02d_%s.mp3" % (idx, _safe_slug_part(seg["speaker"]))
        seg["filename"] = fname
        seg["index"] = idx
        if vid not in voice_idx:
            voice_idx[vid] = len(by_voice)
            by_voice.append({
                "voiceId": vid,
                "voiceName": seg["voiceName"],
                "libraryName": seg["libraryName"],
                "speakers": [],
                "parts": [],
                "files": [],
            })
        group = by_voice[voice_idx[vid]]
        if seg["speaker"] not in group["speakers"]:
            group["speakers"].append(seg["speaker"])
        group["parts"].append("Parte %02d" % idx)
        group["files"].append(fname)

    lines.extend([
        "## Elenco e ordem sugerida (para trocar de voz o mínimo possível)",
    ])
    for g_i, g in enumerate(by_voice, 1):
        extra = " — na biblioteca: `%s`" % g["libraryName"] if g["libraryName"] != g["voiceName"] else ""
        lines.append(
            "%d. **%s** (`%s`%s) — %s — gerar: %s (%s)"
            % (g_i, g["voiceName"], g["voiceId"], extra, ", ".join(g["speakers"]), ", ".join(g["parts"]), ", ".join("`%s`" % f for f in g["files"]))
        )
    lines.append("")

    for seg in resolved:
        lines.extend([
            "---",
            "### Parte %02d — %s" % (seg["index"], seg["speaker"]),
            "- **Voice:** `%s` (`%s`)" % (seg["voiceName"], seg["voiceId"]),
            "- **Role:** `%s`" % seg["role"],
            "- **Arquivo sugerido:** `%s`" % seg["filename"],
            "",
            "```text",
            seg["text"],
            "```",
            "",
        ])

    lines.extend([
        "## Ao terminar",
        "Anexe os %d arquivos `.mp3` gerados no chat (mantendo os nomes sugeridos ou informando a ordem)." % len(resolved),
    ])
    return "\n".join(lines)
