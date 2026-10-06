"""Incident bf8346a1 economy_engine: a day-old PASS record (written under an older, laxer L1) was reused for identical bytes, so a
unit whose named import had no export was approved and the project failed at the merge."""
import asyncio
from types import SimpleNamespace

from conductor import verification_wiring as vw
from conductor.verification_record import LevelResult, VerificationRecord


def _record(unit_id="u"):
    return VerificationRecord(unit_id=unit_id, input_hash="h", patch_rounds=0, levels={
        1: LevelResult(level=1, verdict="PASS", checks=[]),
        2: LevelResult(level=2, verdict="PASS", checks=[]),
    })


def _run(l1_verdict, tmp_path, monkeypatch):
    w = vw.VerificationWiring()
    monkeypatch.setattr(vw, "_resolve_unit_dir", lambda u: tmp_path)
    monkeypatch.setattr(w, "_load_cached_record", lambda *a, **k: _record())
    monkeypatch.setattr(w, "_save_verification_record", lambda *a, **k: None)
    calls = []

    def l1(u):
        calls.append(1)
        return LevelResult(level=1, verdict=l1_verdict, checks=[])

    async def patch(u, prompt):
        return None

    unit = SimpleNamespace(id="u", platform="phaser")
    rec = asyncio.run(w.run_verification_pipeline_with_record(
        unit=unit, tier=1, verify_l1=l1, verify_l2=lambda u: _record(), verify_l3=None, verify_l4=None,
        patch_builder=patch, unit_dir=tmp_path, workspace_root=tmp_path, project_id="p"))
    return rec, calls


def test_cache_reused_when_l1_still_passes(tmp_path, monkeypatch):
    rec, calls = _run("PASS", tmp_path, monkeypatch)
    assert rec.levels[1].verdict == "PASS" and calls == [1]


def test_cache_discarded_when_l1_fails_today(tmp_path, monkeypatch):
    rec, calls = _run("FAIL", tmp_path, monkeypatch)
    assert rec is None or rec.levels[1].verdict == "FAIL"
    assert len(calls) >= 1
