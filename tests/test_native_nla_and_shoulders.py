"""Permanent guard tests for native NLA acting, shoulder/spine participation,
and retirement of the locked-shoulder CloudRig hand-pose path (30/12/2026)."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


class TestNativeNlaAndShoulders(unittest.TestCase):
    def test_rocketbox_native_components_registered_and_importable(self):
        reg = json.loads((REPO / "library" / "3d" / "registry.json").read_text(encoding="utf-8"))
        ids = {c["id"]: c for c in reg["components"]}
        for cid in ("char_rocketbox_native_v1", "anim_nla_native_acting_v1", "anim_rhubarb_viseme_v1"):
            self.assertIn(cid, ids, f"Missing component {cid} in library/3d/registry.json")
            mod_path = REPO / ids[cid]["module"]
            self.assertTrue(mod_path.is_file(), f"Missing module {mod_path}")
            compile(mod_path.read_text(encoding="utf-8"), str(mod_path), "exec")

    def test_acting_validator_enforces_clavicle_spine_and_cloudrig_retirement(self):
        src = (REPO / "tools" / "check-3d-acting-and-grounding.py").read_text(encoding="utf-8")
        for token in (
            "MIN_CLAVICLE_RANGE_DEG",
            "MIN_SPINE_RANGE_DEG",
            "RETIRED_CLOUDRIG_TOKENS",
            "clavicleMotionRangeDeg",
            "spineMotionRangeDeg",
            "ombros/clavículas travados",
            "tronco/coluna travado",
        ):
            self.assertIn(token, src)

    def test_docs_and_skills_retire_cloudrig_and_require_motion_preview(self):
        for rel in (
            "AGENTS.md",
            "docs/commands/3d.md",
            ".claude/commands/3d.md",
            ".agents/skills/tiktok-3d-producer/SKILL.md",
            ".agents/skills/blender-3d-director/SKILL.md",
        ):
            txt = (REPO / rel).read_text(encoding="utf-8")
            # Desde 30/12/2026 14:40 BRT: Rocketbox também aposentado; produções novas sem humanos atuando.
            self.assertTrue("char_rocketbox_native_v1" in txt or "Rocketbox" in txt, f"{rel} missing Rocketbox retirement")
            self.assertIn("APOSENTADO", txt.upper(), f"{rel} missing retirement notice")
            self.assertIn("bonequinhos simples de massinha", txt.lower(), f"{rel} missing bonequinho standard")
            self.assertIn("prévia curta", txt.lower(), f"{rel} missing short motion preview gate")


if __name__ == "__main__":
    unittest.main()
