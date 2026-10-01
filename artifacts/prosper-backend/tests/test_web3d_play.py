from pathlib import Path

from conductor import web3d_play


def test_no_state_is_retried_once(monkeypatch):
    calls = []

    def fake(root, keep=None):
        calls.append(1)
        return {"verdict": "no-state"} if len(calls) == 1 else {"verdict": "playable"}

    monkeypatch.setattr(web3d_play, "_check_once", fake)
    out = web3d_play.check(Path("."))
    assert out["verdict"] == "playable" and out["retried"] and len(calls) == 2


def test_a_real_failure_is_not_retried(monkeypatch):
    calls = []
    monkeypatch.setattr(web3d_play, "_check_once", lambda r, k=None: calls.append(1) or {"verdict": "game-error"})
    assert web3d_play.check(Path("."))["verdict"] == "game-error" and len(calls) == 1
