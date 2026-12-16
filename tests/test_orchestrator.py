"""O JSON da agenda tem que bater com os workflows."""
import importlib.util
import os
import subprocess
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _checker():
    path = os.path.join(REPO, "tools", "check-orchestrator.py")
    spec = importlib.util.spec_from_file_location("check_orchestrator", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class OrchestratorSchedule(unittest.TestCase):
    def test_checker_passes_on_repo(self):
        self.assertEqual(_checker().check(REPO), [])

    def test_hook_policy_on_repo(self):
        self.assertEqual(_checker().check_hook_policy(REPO), [])

    def test_script_exit_zero(self):
        proc = subprocess.run(
            [sys.executable, os.path.join(REPO, "tools", "check-orchestrator.py")],
            cwd=REPO, capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("ok:", proc.stdout)
