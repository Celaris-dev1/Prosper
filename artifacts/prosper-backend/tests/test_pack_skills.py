"""Generated agent skills: front matter, the route parser, family skills from the real catalogue, service skills from a source tree."""
import re
from pathlib import Path

import pytest

from conductor.packs import registry, skills


def test_route_parser_finds_methods_and_paths_and_ignores_noise():
    src = """
    app.get('/health', h); app.post("/register", a, b);
    router.put(`/profile`, c); app.delete('/users/:id', d);
    app.use('/', cors()); app.use('/api', r); app.get(name, x);   // variable paths are not routes
    // app.get('/commented') is still matched by a regex parser: acceptable, it is documentation
    axios.get('/not-a-route-of-ours')
    app.get('/health', again);
    """
    r = skills.parse_routes(src)
    assert {"method": "GET", "path": "/health"} in r and {"method": "POST", "path": "/register"} in r and {"method": "PUT", "path": "/profile"} in r
    assert {"method": "DELETE", "path": "/users/:id"} in r and {"method": "USE", "path": "/api"} in r
    assert not any(x["path"] == "/" for x in r) and not any("not-a-route" in x["path"] for x in r)
    assert len([x for x in r if x["path"] == "/health"]) == 1


def test_service_skill_from_a_source_tree(tmp_path):
    svc = tmp_path / "services" / "demo-service"
    svc.mkdir(parents=True)
    (svc / "index.js").write_text("app.get('/ping', h);\napp.post('/things/:id', h);\n")
    (tmp_path / "services" / "_shared").mkdir()
    m = {"id": "celaris.demo", "name": "Demo service", "summary": "Does demo things.", "requires": [{"id": "celaris.core", "range": "^1"}],
         "service": {"paths": ["services/demo-service", "services/_shared"], "ports": ["3999"], "db": ["mongo"], "env": ["JWT_SECRET", "MONGO_URL"]}}
    t = skills.service_skill(m, tmp_path)
    assert t.startswith("---\nname: celaris-demo\n") and "| GET | `/ping` |" in t and "| POST | `/things/:id` |" in t
    assert "`3999`" in t and "- `MONGO_URL`" in t and "mongo" in t and "packs smoke celaris.demo" in t and "## _shared" not in t


@pytest.fixture(scope="module")
def written(tmp_path_factory):
    out = tmp_path_factory.mktemp("skills")
    w = skills.write_all(out)
    return out, w


def test_every_family_has_a_well_formed_skill(written):
    out, w = written
    assert len(w["family"]) >= 10
    for f in w["family"]:
        t = f.read_text()
        m = re.match(r"^---\nname: (prosper-[a-z0-9-]+)\ndescription: (.+)\n---\n", t)
        assert m and f.parent.name == m.group(1), f
        assert "## Templates" in t and "## How the play gate judges it" in t and "do not edit by hand" in t
    assert not (out / "prosper-unknown").exists()


def test_the_3d_strategy_skill_is_accurate(written):
    out, _ = written
    t = (out / "prosper-3d-strategy-3d" / "SKILL.md").read_text()
    assert "`threejs.city_builder.small`" in t and "**Start from `threejs.city_builder.small`**" in t
    assert "| `goal` | int | 10..200 |" in t and "`threejs.strategy_3d.airstrike`" in t
    assert "userData.body = true" in t and "no-response" in t                      # the 3D gate notes
    p = (out / "prosper-physics-toy" / "SKILL.md").read_text()
    assert "idle check" in p and "game-error" in p                                    # the Phaser gate notes
    assert "airstrike" not in p


def test_failing_templates_are_never_recommended_as_a_start(written):
    out, w = written
    packs = registry.primary(registry.discover())
    failing = {i for i, m in packs.items() if m.get("kind") == "template" and m.get("failing")}
    seen_failing_row = False
    for f in w["family"]:
        t = f.read_text()
        start = re.search(r"\*\*Start from `([^`]+)`", t)
        if start:
            assert start.group(1) not in failing, (f, start.group(1))
        seen_failing_row |= "**failing**" in t
    assert failing and seen_failing_row, "the catalogue still has failing templates; the skills must show them as failing"
