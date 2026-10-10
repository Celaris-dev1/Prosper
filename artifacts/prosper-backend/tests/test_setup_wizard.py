"""The first-run setup page: .env merging, key handling, the install job, and that no endpoint hands a key back."""
import os
import stat

import pytest

from core import setup_env, setup_job, setup_providers


def test_write_env_merges_keeps_comments_backs_up_and_locks(tmp_path):
    p = tmp_path / ".env"
    p.write_text('# mine\nKEEP=1\nVYCE_API_KEY="old"\n')
    setup_env.write_env({"VYCE_API_KEY": "new-key-123", "HCN_API_KEY": "h"}, path=p, apply_to_process=False)
    text = p.read_text()
    assert "# mine" in text and "KEEP=1" in text and 'VYCE_API_KEY="new-key-123"' in text and 'HCN_API_KEY="h"' in text
    assert "old" not in text
    assert list(tmp_path.glob(".env.bak.*"))
    assert stat.S_IMODE(p.stat().st_mode) == 0o600
    assert setup_env.read_env(p)["VYCE_API_KEY"] == "new-key-123"


@pytest.mark.parametrize("bad", ["a\nb", "a\x00b"])
def test_write_env_refuses_values_that_break_the_file(tmp_path, bad):
    with pytest.raises(ValueError):
        setup_env.write_env({"X": bad}, path=tmp_path / ".env", apply_to_process=False)


def test_write_env_refuses_bad_names(tmp_path):
    with pytest.raises(ValueError):
        setup_env.write_env({"A B": "x"}, path=tmp_path / ".env", apply_to_process=False)


def test_clean_key_and_mask():
    assert setup_providers.clean_key('  "sk-abc123456, sk-two"\n') == "sk-abc123456"
    assert setup_providers.mask("sk-abcdefghijkl").endswith("ijkl") and "abcdefgh" not in setup_providers.mask("sk-abcdefghijkl")
    assert setup_providers.mask("") == ""


def test_catalog_never_contains_variable_names_or_keys():
    for p in setup_providers.public_catalog():
        assert set(p) == {"id", "label", "base", "model", "note"}


def test_install_job_runs_to_the_end(tmp_path, monkeypatch):
    monkeypatch.setattr(setup_job, "BACKEND", tmp_path)
    monkeypatch.setattr(setup_job, "_browser_path", lambda: "/x")
    job = setup_job.InstallJob(ready_check=lambda: {"ok": True, "detail": "ok"}, install_browser=False)
    job.run()
    snap = job.snapshot()
    assert snap["finished"] and snap["ok"] and snap["percent"] == 100
    assert (tmp_path / "data" / "uploads").is_dir()


def test_install_job_reports_not_ready(tmp_path, monkeypatch):
    monkeypatch.setattr(setup_job, "BACKEND", tmp_path)
    monkeypatch.setattr(setup_job, "_browser_path", lambda: "/x")
    job = setup_job.InstallJob(ready_check=lambda: {"ok": False, "detail": "No AI provider key has been saved yet"}, install_browser=False)
    job.run()
    assert job.finished and not job.ok and job.state["ready"]["status"] == "error"


def test_routes_never_return_a_key(tmp_path, monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from routes import setup_wizard_web as w
    monkeypatch.setattr(setup_env, "ENV_PATH", tmp_path / ".env")
    monkeypatch.setenv("PROSPER_SKIP_LICENSE", "1")
    app = FastAPI(); app.include_router(w.router, prefix="/setup")
    c = TestClient(app)
    assert c.get("/setup").status_code == 200
    body = c.get("/setup/api/state").text
    assert "sk-" not in body
    assert c.post("/setup/api/provider/save", json={"provider": "nope", "key": "sk-aaaaaaaaaa"}).status_code == 400
    assert c.post("/setup/api/provider/save", json={"provider": "vyce", "key": "short"}).status_code == 400
