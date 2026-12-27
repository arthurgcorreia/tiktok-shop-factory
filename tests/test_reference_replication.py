"""Regras de 28/12/2026: replicar a referência, roteiro de vozes e garimpo 3D."""
import json
import os
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
FIX = os.path.join(REPO, "tests", "fixtures", "extratora-wap-3d-v1")


def _script():
    return json.load(open(os.path.join(FIX, "script.json"), encoding="utf-8"))


def _research():
    return json.load(open(os.path.join(FIX, "research.json"), encoding="utf-8"))


def _ready_blueprint():
    scenes = []
    for i in range(1, 5):
        scenes.append({
            "id": "r%02d" % i, "t0": float(i - 1), "t1": float(i),
            "visual": "close do objeto na cena %d" % i,
            "speech": "fala da cena %d" % i,
            "camera": "leve avanço",
            "transitionOut": "corte seco",
        })
    return {
        "status": "ready",
        "createdAt": "2026-12-27",
        "original": False,
        "referenceUrl": "https://www.tiktok.com/@dicasdaloli/video/1234567890123456789",
        "formatObserved": "3d",
        "durationS": 50,
        "hook": "close estranho do objeto nos 2 primeiros segundos",
        "visualStyle": "3D clay com luz de estúdio da referência",
        "characters": "personagem da referência, não o de outro vídeo nosso",
        "sets": "cozinha da referência",
        "palette": "tons quentes da referência",
        "framing": "close e plano médio alternados",
        "camera": "avanço suave e cortes no tempo da fala",
        "cuts": "troca a cada 2 segundos como o original",
        "transitions": "corte seco, sem swipe padrão",
        "captions": "legendas curtas no centro-baixo",
        "narrative": "curiosidade, mecanismo, produto, pergunta",
        "voices": {"count": 1, "notes": "um narrador no mesmo tom da referência"},
        "sound": "música baixa e efeito em cada corte",
        "scenes": scenes,
    }


def _new_script():
    s = _script()
    s["createdAt"] = "2026-12-27"
    s["format"] = "3d"
    s["hashtagCounts"] = {
        "#tiktokshopbrasil": 2500000, "#limpezadesofa": 180000, "#extratora": 95000,
        "#spotcleaner": 64000, "#dicasdecasa": 4200000,
    }
    s["cover"] = dict(s.get("cover") or {}, notes="Capa dedicada com o produto em foto original e título fora do rosto.")
    s["retentionFixes"] = [
        "gancho e primeiro frame seguem a referência",
        "personagem entra depois do gancho como na referência",
    ]
    words = s["voiceText"]
    s["voiceSegments"] = [{
        "speaker": "Narrador",
        "role": "narrator",
        "voiceId": "CstacWqMhJQlnfLPxRG4",
        "voiceName": "Will",
        "text": words,
        "emotion": "curious",
        "intonation": "sobe no gancho e desce na explicação",
        "emphasis": "extratora",
        "pauseAfterMs": 120,
    }]
    s["narrationPlan"] = {
        "voiceCount": 1,
        "cast": [{
            "speaker": "Narrador",
            "role": "narrator",
            "voiceId": "CstacWqMhJQlnfLPxRG4",
            "voiceName": "Will",
            "why": "a referência usa um narrador único",
        }],
        "lines": [
            {"sceneId": "s01", "speaker": "Narrador", "voiceId": "CstacWqMhJQlnfLPxRG4",
             "text": "Como funciona uma extratora de sujeira?", "emotion": "curious",
             "intonation": "pergunta", "pauses": "short pause", "emphasis": "extratora"},
            {"sceneId": "s02", "speaker": "Narrador", "voiceId": "CstacWqMhJQlnfLPxRG4",
             "text": "Olha o seu sofá por dentro.", "emotion": "serious",
             "intonation": "grave", "pauses": "vírgula", "emphasis": "dentro"},
            {"sceneId": "s03", "speaker": "Narrador", "voiceId": "CstacWqMhJQlnfLPxRG4",
             "text": "A extratora faz três coisas.", "emotion": "excited",
             "intonation": "sobe", "pauses": "ponto", "emphasis": "três"},
            {"sceneId": "s04", "speaker": "Narrador", "voiceId": "CstacWqMhJQlnfLPxRG4",
             "text": "Toca em extratora Wap aqui embaixo.", "emotion": "warm",
             "intonation": "convite", "pauses": "fim", "emphasis": "aqui embaixo"},
        ],
        "copyNotes": "Copy falada em pt-BR natural, frases curtas por cena.",
    }
    s["referenceReplication"] = {
        "hook": "mesmo tipo de abertura da referência",
        "visualStyle": "mesmo estilo 3D da referência",
        "characters": "mesmo desenho de personagem da referência",
        "sets": "mesmo tipo de cenário da referência",
        "palette": "mesma paleta da referência",
        "framing": "mesmos enquadramentos da referência",
        "camera": "mesmos movimentos de câmera",
        "cuts": "mesmo ritmo de cortes",
        "transitions": "mesmas transições",
        "captions": "mesmo estilo de legenda",
        "narrative": "mesma ordem narrativa",
        "voices": "uma voz, como a referência",
        "sound": "música e SFX no mesmo desenho",
    }
    checks = dict(s.get("checks") or {})
    checks["followsReferenceConstruction"] = {"ok": True, "note": "replica gancho, cortes e paleta da referência"}
    s["checks"] = checks
    return s


class BlueprintAndNarration(unittest.TestCase):
    def test_old_script_still_passes(self):
        from tsf import contracts as K
        errs, _ = K.validate_script(_script(), _research())
        self.assertEqual(errs, [])

    def test_blueprint_ready_passes(self):
        from tsf.blueprint import validate_blueprint
        self.assertEqual(validate_blueprint(_ready_blueprint()), [])

    def test_blueprint_draft_fails(self):
        from tsf.blueprint import blueprint_template, validate_blueprint
        draft = blueprint_template({"durationS": 12, "link": "https://vt.tiktok.com/XXXX/"}, [{"t": 2}, {"t": 5}], [])
        errs = validate_blueprint(draft)
        self.assertTrue(errs)

    def test_new_script_requires_narration_plan(self):
        from tsf import contracts as K
        s = _new_script()
        s.pop("narrationPlan")
        errs, _ = K.validate_script(s, _research())
        self.assertTrue(any("narrationPlan" in e for e in errs), errs)

    def test_new_script_complete_passes(self):
        from tsf import contracts as K
        errs, _ = K.validate_script(_new_script(), _research())
        self.assertEqual(errs, [], errs)

    def test_new_script_allows_other_narrator(self):
        from tsf import voices as V
        res = V.resolve_segment_voice({
            "speaker": "Narrador", "role": "narrator",
            "voiceId": "GDzHdQOi6jjf8zaXhCYD", "voiceName": "Raquel - For Conversational",
            "text": "Oi",
        }, allow_alt_narrator=True)
        self.assertEqual(res["voiceId"], "GDzHdQOi6jjf8zaXhCYD")

    def test_old_rule_still_requires_will(self):
        from tsf import voices as V
        with self.assertRaises(ValueError):
            V.resolve_segment_voice({
                "speaker": "Narrador", "role": "narrator",
                "voiceId": "GDzHdQOi6jjf8zaXhCYD", "voiceName": "Raquel",
                "text": "Oi",
            })


class GarimpoPrefer3d(unittest.TestCase):
    def test_rank_puts_3d_first(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "garimpo_videos_ia", os.path.join(REPO, "scripts", "garimpo_videos_ia.py"))
        g = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(g)
        pool = [
            {"videoId": "1", "title": "achadinho 2d infográfico", "views": 900000},
            {"videoId": "2", "title": "explicador 3D massinha", "views": 80000},
            {"videoId": "3", "title": "produto viral", "views": 200000},
        ]
        ranked = g.rank_candidates(pool, "3d")
        self.assertEqual([c["videoId"] for c in ranked], ["2", "3", "1"])
        self.assertEqual(g.format_hint(pool[1]), "3d")


class VisualQaLegacy(unittest.TestCase):
    def test_old_delivery_folder_passes(self):
        sys.path.insert(0, os.path.join(REPO, "tools"))
        from importlib.machinery import SourceFileLoader
        mod = SourceFileLoader("visual_reference_qa", os.path.join(REPO, "tools", "visual-reference-qa.py")).load_module()
        folder = os.path.join(REPO, "deliveries", "cera-cabelo-fixacao-2d-v1")
        self.assertEqual(mod.check(folder), [])

    def test_new_work_folder_without_blueprint_fails(self):
        sys.path.insert(0, os.path.join(REPO, "tools"))
        from importlib.machinery import SourceFileLoader
        mod = SourceFileLoader("visual_reference_qa", os.path.join(REPO, "tools", "visual-reference-qa.py")).load_module()
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "deliverable.json"), "w", encoding="utf-8") as fh:
                json.dump({"slug": "produto-novo-3d-v1", "createdAt": "2026-12-27", "format": "3d-explainer"}, fh)
            errs = mod.check(tmp)
            self.assertTrue(any("blueprint" in e for e in errs), errs)


class CliBlueprintStage(unittest.TestCase):
    def test_blueprint_command_exists(self):
        from tsf.cli import build_parser
        p = build_parser()
        a = p.parse_args(["blueprint", "algum-slug"])
        self.assertEqual(a.cmd, "blueprint")
        run = p.parse_args(["run", "https://vt.tiktok.com/XXXX/"])
        self.assertIsNone(run.format)
