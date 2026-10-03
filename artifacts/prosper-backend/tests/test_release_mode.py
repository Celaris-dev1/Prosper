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


def _release_tree(tmp_path, keys=True, private=False):
    """A minimal backend folder the release script can look at."""
    repo = tmp_path / "repo"; root = repo / "artifacts" / "prosper-backend"
    (root / "core").mkdir(parents=True); (root / "conductor" / "packs").mkdir(parents=True)
    (root / "core" / "license_verifier.py").write_text("# stub")
    if keys:
        (root / "core" / "license_public_key.pem").write_text("-----BEGIN PUBLIC KEY-----\nabc\n-----END PUBLIC KEY-----\n")
        (root / "conductor" / "packs" / "pack_signing_public.pem").write_text("-----BEGIN PUBLIC KEY-----\nabc\n-----END PUBLIC KEY-----\n")
    if private:
        (repo / "notes.txt").write_text("-----BEGIN PRIVATE KEY-----\nsecret\n-----END PRIVATE KEY-----\n")
    return repo, root


def _run_release(repo, root, *args, env_extra=None):
    env = {"PATH": "/usr/bin:/bin", "PROSPER_RELEASE_ROOT": str(root), "PROSPER_RELEASE_REPO": str(repo), **(env_extra or {})}
    return subprocess.run([sys.executable, str(ROOT / "scripts/make_release.py"), *args], capture_output=True, text=True, env=env)


def test_strict_release_needs_the_shipped_public_keys(tmp_path):
    repo, root = _release_tree(tmp_path, keys=False)
    r = _run_release(repo, root, "--strict"); assert r.returncode == 1 and "license_public_key.pem is missing" in r.stdout and "pack_signing_public.pem is missing" in r.stdout
    assert _run_release(repo, root, "--check").returncode == 0, "the plain check (CI) does not need the keys"
    repo, root = _release_tree(tmp_path / "ok")
    r = _run_release(repo, root, "--strict"); assert r.returncode == 0 and True


def test_strict_release_refuses_a_private_key_anywhere_in_the_repo_and_owner_secrets_in_the_environment(tmp_path):
    repo, root = _release_tree(tmp_path, private=True)
    r = _run_release(repo, root, "--check", "--strict"); assert r.returncode == 1 and "contains a private key" in r.stdout
    repo2, root2 = _release_tree(tmp_path / "two")
    r = _run_release(repo2, root2, "--check", "--strict", env_extra={"STRIPE_WEBHOOK_SECRET": "whsec_x"}); assert r.returncode == 1 and "STRIPE_WEBHOOK_SECRET" in r.stdout
    assert _run_release(repo2, root2, "--check", "--strict").returncode == 0


def test_the_licence_audit_blocks_by_default_only_in_a_release_build(monkeypatch, tmp_path):
    monkeypatch.setattr(release, "RELEASE_MARKER", tmp_path / "RELEASE"); monkeypatch.delenv("PROSPER_LICENSE_BLOCK", raising=False)
    assert not release.license_block_enabled()
    monkeypatch.setenv("PROSPER_LICENSE_BLOCK", "1"); assert release.license_block_enabled()
    monkeypatch.delenv("PROSPER_LICENSE_BLOCK"); (tmp_path / "RELEASE").write_text("x"); assert release.license_block_enabled()
    monkeypatch.setenv("PROSPER_LICENSE_BLOCK", "0"); assert not release.license_block_enabled()
