from core import cost_router


def _order(monkeypatch, **keys):
    for k in ("SILICONFLOW_API_KEY", "HCN_API_KEY", "NVIDIA_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    for k, v in keys.items():
        monkeypatch.setenv(k, v)
    return [a[0] for a in cost_router.build_attempt_list("code", 0.0, 2000)]


def test_siliconflow_is_first_when_keyed(monkeypatch):
    got = _order(monkeypatch, SILICONFLOW_API_KEY="k", HCN_API_KEY="k", NVIDIA_API_KEY="k")
    assert got[:3] == ["siliconflow", "hcn", "nvidia"]


def test_siliconflow_absent_without_key(monkeypatch):
    assert "siliconflow" not in _order(monkeypatch, HCN_API_KEY="k", NVIDIA_API_KEY="k")
