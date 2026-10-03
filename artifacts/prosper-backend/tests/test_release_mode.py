"""A release build ignores PROSPER_DEV_MODE; a developer build honours it."""
import runpy
import subprocess
import sys
from pathlib import Path

import pytest

from core import release

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def clean(monkeypatch, tmp_path):
    monkeypatch.delenv("PROSPER_DEV_MODE", raising=False)
    monkeypatch.delenv("PROSPER_RELEASE", raising=False)
    monkeypatch.setattr(release, "RELEASE_MARKER", tmp_path / "RELEASE")


def test_dev_build_honours_the_bypass(monkeypatch):
    assert not release.dev_mode() and not release.is_release()
    monkeypatch.setenv("PROSPER_DEV_MODE", "true")
    assert release.dev_mode() and release.dev_mode_requested()


@pytest.mark.parametrize("how", ["env", "marker"])
def test_release_build_ignores_the_bypass(monkeypatch, tmp_path, how, caplog):
    monkeypatch.setenv("PROSPER_DEV_MODE", "1")
    if how == "env":
        monkeypatch.setenv("PROSPER_RELEASE", "yes")
    else:
        (tmp_path / "RELEASE").write_text("x")
    assert release.is_release() and release.dev_mode_requested() and not release.dev_mode()
    assert "licence check stays ON" in caplog.text


def test_main_uses_the_guard_everywhere():
    src = (ROOT / "main.py").read_text()
    assert 'os.getenv("PROSPER_DEV_MODE"' not in src, "main.py must go through core.release.dev_mode()"
    assert src.count("_dev_mode()") >= 3 and '"release":' in src


def test_make_release_refuses_when_the_bypass_is_on(monkeypatch, tmp_path):
    env = {"PATH": "/usr/bin:/bin", "PROSPER_DEV_MODE": "true"}
    r = subprocess.run([sys.executable, str(ROOT / "scripts/make_release.py"), "--check"], capture_output=True, text=True, env=env)
    assert r.returncode == 1 and "RELEASE BLOCKED" in r.stdout
    r = subprocess.run([sys.executable, str(ROOT / "scripts/make_release.py"), "--check"], capture_output=True, text=True, env={"PATH": "/usr/bin:/bin"})
    assert r.returncode == 0 and "release checks passed" in r.stdout, r.stdout
