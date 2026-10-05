"""Same failure repeating on a unit escalates to the next provider on the ladder."""
from conductor import escalation as esc


def _fresh(monkeypatch):
    monkeypatch.setenv("PROSPER_ESCALATION_PROVIDERS", "p1,p2")
    return esc.Tracker()


def test_signature_ignores_identifiers():
    a = esc.signature("INTEGRATION_UNWIRED: glue imports './foo123' which does not exist")
    b = esc.signature("INTEGRATION_UNWIRED: glue imports './bar9' which does not exist")
    assert a == b and a


def test_repeat_escalates_and_climbs(monkeypatch):
    t = _fresh(monkeypatch)
    note = "REGEN_DEAD_STUB: glue imports x which does not exist"
    assert t.record("p", "u", note) == (1, 0)
    assert t.provider_for("p", "u") is None
    assert t.record("p", "u", note)[1] == 1
    assert t.provider_for("p", "u") == "p1"
    t.record("p", "u", note)
    assert t.provider_for("p", "u") == "p2"
    t.record("p", "u", note)
    assert t.provider_for("p", "u") == "p2"   # capped at top of ladder


def test_different_failure_resets_count_keeps_level(monkeypatch):
    t = _fresh(monkeypatch)
    note = "EMPTY_BUILD: nothing placeholder"
    t.record("p", "u", note); t.record("p", "u", note)
    assert t.record("p", "u", "FABRICATED_BACKEND: invented")[0] == 1
    assert t.provider_for("p", "u") == "p1"


def test_clear(monkeypatch):
    t = _fresh(monkeypatch)
    t.record("p", "u", "EMPTY_BUILD"); t.record("p", "u", "EMPTY_BUILD")
    t.clear("p", "u")
    assert t.provider_for("p", "u") is None
