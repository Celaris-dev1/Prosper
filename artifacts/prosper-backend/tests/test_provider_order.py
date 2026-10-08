from core import cost_router


_ONLY = {"xkiro", "siliconflow", "hcn", "nvidia"}


def _attempts(*args):
    """The order among the four providers these tests set keys for. Primaries that a build host also has keys for (Mistral, Vyce, ...)
    sit ahead of them, so they are left out of the comparison."""
    return [a for a in cost_router.build_attempt_list(*args) if a[0] in _ONLY]


def _order(monkeypatch, **keys):
    for k in ("XKIRO_API_KEY", "SILICONFLOW_API_KEY", "HCN_API_KEY", "NVIDIA_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    for k, v in keys.items():
        monkeypatch.setenv(k, v)
    return [a[0] for a in _attempts("code", 0.0, 2000)]


def test_siliconflow_is_first_when_keyed(monkeypatch):
    got = _order(monkeypatch, SILICONFLOW_API_KEY="k", HCN_API_KEY="k", NVIDIA_API_KEY="k")
    assert got[:3] == ["siliconflow", "hcn", "nvidia"]


def test_siliconflow_absent_without_key(monkeypatch):
    assert "siliconflow" not in _order(monkeypatch, HCN_API_KEY="k", NVIDIA_API_KEY="k")


def test_xkiro_is_first_and_takes_several_keys(monkeypatch):
    monkeypatch.setenv("XKIRO_API_KEY", "a,b")
    monkeypatch.setenv("HCN_API_KEY", "k")
    monkeypatch.setenv("NVIDIA_API_KEY", "k")
    monkeypatch.delenv("SILICONFLOW_API_KEY", raising=False)
    att = _attempts("code", 0.0, 2000)
    assert att[0][0] == "xkiro" and att[0][2] == "mistralai/mistral-large-2512" and att[0][3] == ["a", "b"]
