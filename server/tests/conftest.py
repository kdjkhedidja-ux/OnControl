"""Collect each tests/test_*.py as one test and run it in a fresh process (they are standalone scripts)."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SERVER = Path(__file__).resolve().parent.parent


def _needs(name):
    """Why a test cannot run here (None if it can)."""
    if name == "test_agent_privileges.py" and (os.geteuid() != 0 and not shutil.which("sudo")):
        return "needs root or sudo"
    if name in {"test_browser.py", "test_egress.py", "test_explorer.py", "test_healer.py", "test_paywall.py",
                "test_journey_secrets.py", "test_journey_account.py", "test_sandbox_live.py"}:
        try:
            import playwright  # noqa: F401
        except ImportError:
            return "needs playwright + chromium"
    return None


def pytest_collect_file(parent, file_path):
    if file_path.parent == SERVER / "tests" and file_path.name.startswith("test_") and file_path.suffix == ".py":
        return ScriptFile.from_parent(parent, path=file_path)


class ScriptFile(pytest.File):
    def collect(self):
        yield ScriptItem.from_parent(self, name=self.path.stem)


class ScriptItem(pytest.Item):
    def runtest(self):
        why = _needs(self.path.name)
        if why:
            pytest.skip(why)
        r = subprocess.run([sys.executable, str(self.path)], cwd=SERVER, capture_output=True, text=True,
                           timeout=int(os.environ.get("TEST_TIMEOUT", "300")))
        if r.returncode == 77:   # the script says this machine cannot run it: report NOT RUN, never PASS
            pytest.skip((r.stdout.strip().splitlines() or ["not run"])[-1][:200])
        if r.returncode != 0:
            raise ScriptFailed((r.stdout[-3000:] + "\n" + r.stderr[-6000:]).strip())

    def repr_failure(self, excinfo):
        return str(excinfo.value) if isinstance(excinfo.value, ScriptFailed) else super().repr_failure(excinfo)

    def reportinfo(self):
        return self.path, 0, self.name


class ScriptFailed(Exception):
    pass
