import importlib.util
import os
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD_PATH = os.path.join(REPO, "tools", "validate-element-map.py")
spec = importlib.util.spec_from_file_location("validate_element_map", MOD_PATH)
VEM = importlib.util.module_from_spec(spec)
spec.loader.exec_module(VEM)


def _valid_map():
    return {
        "version": "2.0",
        "slug": "teste-2d-v2",
        "format": "2d-hyperframes",
        "editFormat": "standard",
        "fps": 30,
        "durationSec": 6.0,
        "scenes": [
            {
                "id": "s1",
                "startSec": 0.0,
                "endSec": 6.0,
                "elements": [
                    {
                        "id": "s1-char",
                        "name": "Personagem principal",
                        "type": "character",
                        "visualQuality": "illustration",
                        "talks": True,
                        "components": [
                            {"id": "s1-eyes", "part": "eyes", "name": "Olhos", "animation": "piscada natural via scaleY"},
                            {"id": "s1-mouth", "part": "mouth", "name": "Boca", "animation": "lip-sync silabico"},
                            {"id": "s1-arm", "part": "arms", "name": "Braco", "animation": "gesto expressivo"},
                        ],
                        "characterMotion": {
                            "lipSync": "abertura de boca sincronizada por silaba",
                            "blink": "piscada a cada 2.4s",
                            "headMotion": "inclinacao leve ao falar",
                            "bodyMotion": "respiracao continua",
                            "gestures": "mao aponta para a lingua",
                            "idle": "balanco organico suave",
                        },
                        "animations": {
                            "entrance": {"type": "pop-in", "startSec": 0.0, "durationSec": 0.35},
                            "idle": {"type": "breathe-and-bob", "startSec": 0.35, "endSec": 6.0},
                            "emphasis": [{"type": "gesture-bounce", "timeSec": 1.8, "durationSec": 0.3}],
                        },
                        "sfx": [
                            {"event": "entrance", "timeSec": 0.0, "sfx": "pop/pop-clean-v1.wav"},
                            {"event": "emphasis", "timeSec": 1.82, "sfx": "transition/transition-swoosh-padrao-v1.wav"},
                        ],
                    },
                    {
                        "id": "s1-badge",
                        "name": "Badge topo",
                        "type": "badge",
                        "visualQuality": "ui-justified",
                        "rawShapeJustification": "pill de legenda no estilo da referencia viral",
                        "animations": {
                            "entrance": {"type": "slide-down", "startSec": 0.2, "durationSec": 0.3},
                            "idle": {"type": "pulse-soft", "startSec": 0.5, "endSec": 6.0},
                        },
                        "sfx": [
                            {"event": "entrance", "timeSec": 0.22, "sfx": "notification/notification-short-ping-ov1.wav"},
                        ],
                    },
                ],
            }
        ],
    }


def _write_project(root, animate_badge=True, animate_mouth=True, extra_unmapped=False, raw_rect_clip=False):
    comp = os.path.join(root, "compositions")
    os.makedirs(comp, exist_ok=True)
    badge_js = 'tl.fromTo("#s1-badge",{y:-20},{y:0,duration:0.3},0.2);' if animate_badge else ""
    mouth_js = 'tl.to("#s1-mouth",{scaleY:1.3,duration:0.2},0.5);' if animate_mouth else ""
    extra_html = '<div id="s1-ghost" class="clip" data-start="0" data-duration="6">solto</div>' if extra_unmapped else ""
    clip_svg = '<svg><defs><clipPath id="bad-wipe"><rect x="0" y="0" width="500" height="500"/></clipPath></defs></svg>' if raw_rect_clip else ""
    html = f"""<template>
<div id="root" data-composition-id="s1" data-width="1080" data-height="1920" data-duration="6">
  <div id="s1-char" class="clip" data-start="0" data-duration="6">
    <svg><g id="s1-eyes"></g><g id="s1-mouth"></g><g id="s1-arm"></g></svg>
  </div>
  <div id="s1-badge" class="clip" data-start="0.2" data-duration="5.8"></div>
  {extra_html}
  {clip_svg}
</div>
<script>
const tl = gsap.timeline({{paused:true}});
tl.fromTo("#s1-char",{{scale:0.7}},{{scale:1,duration:0.35}},0);
tl.to("#s1-eyes",{{scaleY:0.1,duration:0.1}},1.0);
{mouth_js}
tl.to("#s1-arm",{{rotation:-15,duration:0.3}},0.8);
{badge_js}
window.__timelines["s1"] = tl;
</script>
</template>"""
    with open(os.path.join(comp, "s1.html"), "w", encoding="utf-8") as fh:
        fh.write(html)
    idx = """<!doctype html><html><body>
<audio id="sfx1" src="assets/sfx/a.wav" data-start="0.0"></audio>
<audio id="sfx2" src="assets/sfx/b.wav" data-start="0.22"></audio>
<audio id="sfx3" src="assets/sfx/c.wav" data-start="1.82"></audio>
</body></html>"""
    with open(os.path.join(root, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(idx)


class ElementMapValidationTest(unittest.TestCase):
    def test_valid_map_and_project_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            _write_project(tmp)
            errs, _, stats = VEM.validate_element_map(_valid_map(), project_dir=tmp)
            self.assertEqual(errs, [])
            self.assertEqual(stats["elements"], 2)
            self.assertEqual(stats["components"], 3)
            self.assertEqual(stats["talkingCharacters"], 1)
            self.assertEqual(stats["sfxCues"], 3)

    def test_static_element_in_html_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            _write_project(tmp, animate_badge=False)
            errs, _, _ = VEM.validate_element_map(_valid_map(), project_dir=tmp)
            self.assertTrue(any("s1-badge" in e and "estático" in e for e in errs), errs)

    def test_character_subcomponent_not_animated_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            _write_project(tmp, animate_mouth=False)
            errs, _, _ = VEM.validate_element_map(_valid_map(), project_dir=tmp)
            self.assertTrue(any("s1-mouth" in e and "estático" in e for e in errs), errs)

    def test_character_missing_components_list_fails(self):
        data = _valid_map()
        del data["scenes"][0]["elements"][0]["components"]
        errs, _, _ = VEM.validate_element_map(data)
        self.assertTrue(any("components[]" in e for e in errs), errs)

    def test_raw_rect_clippath_in_html_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            _write_project(tmp, raw_rect_clip=True)
            errs, _, _ = VEM.validate_element_map(_valid_map(), project_dir=tmp)
            self.assertTrue(any("clipPath retangular bruto" in e for e in errs), errs)

    def test_missing_visual_quality_fails(self):
        data = _valid_map()
        del data["scenes"][0]["elements"][1]["visualQuality"]
        errs, _, _ = VEM.validate_element_map(data)
        self.assertTrue(any("visualQuality" in e for e in errs), errs)

    def test_unmapped_clip_in_html_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            _write_project(tmp, extra_unmapped=True)
            errs, _, _ = VEM.validate_element_map(_valid_map(), project_dir=tmp)
            self.assertTrue(any("s1-ghost" in e for e in errs), errs)

    def test_talking_character_without_lipsync_fails(self):
        data = _valid_map()
        data["scenes"][0]["elements"][0]["characterMotion"]["lipSync"] = ""
        errs, _, _ = VEM.validate_element_map(data)
        self.assertTrue(any("lipSync" in e for e in errs), errs)

    def test_missing_or_misaligned_sfx_fails(self):
        data = _valid_map()
        data["scenes"][0]["elements"][1]["sfx"][0]["timeSec"] = 1.5
        errs, _, _ = VEM.validate_element_map(data)
        self.assertTrue(any("sem SFX alinhado" in e for e in errs), errs)

    def test_drop_aura_music_only_allows_no_sfx(self):
        data = _valid_map()
        data["editFormat"] = "drop-aura"
        for el in data["scenes"][0]["elements"]:
            el["sfx"] = []
        errs, _, _ = VEM.validate_element_map(data)
        self.assertEqual(errs, [])

    def test_portable_commands_exist(self):
        expected = [
            "docs/commands/2d.md",
            "docs/commands/3d.md",
            "docs/EFEITOS_2D_PROFISSIONAIS.md",
            ".claude/commands/2d.md",
            ".claude/commands/3d.md",
            ".claude/skills/2d/SKILL.md",
            ".claude/skills/3d/SKILL.md",
            ".cursor/commands/2d.md",
            ".cursor/commands/3d.md",
            ".agents/skills/2d/SKILL.md",
            ".agents/skills/3d/SKILL.md",
            ".gemini/commands/2d.toml",
            ".gemini/commands/3d.toml",
        ]
        for rel in expected:
            self.assertTrue(os.path.isfile(os.path.join(REPO, rel)), f"ausente: {rel}")


if __name__ == "__main__":
    unittest.main()
