from conductor import outage


def test_classify():
    assert outage.classify("HTTP 503 service unavailable") == "weather"
    assert outage.classify("429 too many requests") == "weather"
    assert outage.classify("insufficient_quota: you exceeded your usage cap") == "never"
    assert outage.classify("401 invalid api key") == "never"
    assert outage.classify("REGEN_DEAD_STUB no update()") is None


def test_never_beats_weather():
    assert outage.classify("429 insufficient_quota") == "never"


def test_schedule(monkeypatch):
    assert [outage.wait_for(i) for i in range(1, 7)] == [60, 120, 300, 600, 900, 900]
    assert not outage.exhausted(5) and outage.exhausted(6)
    monkeypatch.setenv("PROSPER_OUTAGE_SCALE", "0")
    assert outage.wait_for(1) == 0


def _queue():
    from types import SimpleNamespace
    from conductor.queue import BuildQueue
    q = BuildQueue.__new__(BuildQueue)
    q._retries, q._weather = {}, {}
    q.plan = SimpleNamespace(spec=SimpleNamespace(id="p"))
    q.store = SimpleNamespace(set_unit_state=lambda *a: None)
    return q


def _fail(notes):
    from conductor.models import UnitBuildResult, UnitState
    return UnitBuildResult(unit_id="u", state=UnitState.FAILED, notes=notes)


def test_queue_weather_keeps_regen_budget(monkeypatch):
    monkeypatch.setenv("PROSPER_OUTAGE_SCALE", "0")
    q = _queue()
    assert q._should_continue(_fail("HTTP 503 unavailable")) is True
    assert q._weather["u"] == 1 and q._retries == {}


def test_queue_usage_cap_halts():
    assert _queue()._should_continue(_fail("429 insufficient_quota")) is False
