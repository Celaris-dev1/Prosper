"""The service smoke harness judges real Node processes correctly: boots, crashes, never listens, dies after answering, answers 404."""
import shutil
import socket
import textwrap
from pathlib import Path

import pytest

from conductor.packs import smoke

pytestmark = pytest.mark.skipif(not (shutil.which("node") and shutil.which("lsof")), reason="needs node and lsof")


def free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def svc(tmp_path: Path, name: str, code: str) -> Path:
    d = tmp_path / name
    d.mkdir()
    (d / "index.js").write_text(textwrap.dedent(code))
    (d / "package.json").write_text('{"name":"%s","main":"index.js"}' % name)
    return d


@pytest.fixture(autouse=True)
def quick(monkeypatch):
    monkeypatch.setattr(smoke, "BOOT_SECONDS", 4)
    monkeypatch.setattr(smoke, "ALIVE_SECONDS", 0.8)


def test_a_healthy_service_boots(tmp_path):
    p = free_port()
    d = svc(tmp_path, "ok", f"require('http').createServer((q,r)=>{{r.statusCode=q.url==='/health'?200:404;r.end('{{}}')}}).listen({p});")
    r = smoke.boot(d, {"PATH": "/usr/bin:/opt/node22/bin"}, [p])
    assert r["verdict"] == "boots" and r["ports"] == [p] and r["answered"] == {"path": "/health", "status": 200} and r["declared"] is True, r


def test_a_404_still_counts_as_serving_http(tmp_path):
    p = free_port()
    d = svc(tmp_path, "nf", f"require('http').createServer((q,r)=>{{r.statusCode=404;r.end()}}).listen({p});")
    r = smoke.boot(d, {"PATH": "/usr/bin:/opt/node22/bin"}, [])
    assert r["verdict"] == "boots" and r["answered"]["status"] == 404, r


def test_a_service_that_exits_is_a_crash_with_its_output(tmp_path):
    d = svc(tmp_path, "boom", "console.error('MongoServerSelectionError: nope'); process.exit(1);")
    r = smoke.boot(d, {"PATH": "/usr/bin:/opt/node22/bin"}, [])
    assert r["verdict"] == "crash" and "MongoServerSelectionError" in r["detail"], r


def test_a_service_that_never_binds_a_port_is_flagged(tmp_path):
    d = svc(tmp_path, "idle", "setInterval(()=>{}, 1000);")
    assert smoke.boot(d, {"PATH": "/usr/bin:/opt/node22/bin"}, [])["verdict"] == "no-listen"


def test_a_service_that_dies_right_after_answering_fails(tmp_path):
    p = free_port()
    d = svc(tmp_path, "die", f"const s=require('http').createServer((q,r)=>{{r.end('x'); setTimeout(()=>process.exit(2),100)}}).listen({p});")
    assert smoke.boot(d, {"PATH": "/usr/bin:/opt/node22/bin"}, [p])["verdict"] == "died-after-boot"


def test_a_port_that_does_not_speak_http_is_flagged(tmp_path):
    p = free_port()
    d = svc(tmp_path, "raw", f"require('net').createServer((c)=>c.destroy()).listen({p});")
    assert smoke.boot(d, {"PATH": "/usr/bin:/opt/node22/bin"}, [p])["verdict"] == "no-answer"


def test_environment_has_strong_dummy_secrets_and_unreachable_databases(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "real-looking-secret")
    monkeypatch.setenv("MONGO_URL", "mongodb://prod/real")
    env = smoke._env_for({"service": {"env": ["MONGO_URL", "REDIS_URL", "POSTGRES_PASSWORD", "POSTGRES_HOST", "POSTGRES_USER", "IDENTITY_PORT", "INTERNAL_API_KEY"]}})
    assert env["MONGO_URL"] == "mongodb://127.0.0.1:1/smoke" and env["REDIS_URL"].startswith("redis://127.0.0.1:1")
    assert env["POSTGRES_HOST"] == "127.0.0.1" and env["POSTGRES_USER"] == "smoke" and len(env["POSTGRES_PASSWORD"]) >= 32 and len(env["INTERNAL_API_KEY"]) >= 32
    assert "IDENTITY_PORT" not in env, "a service keeps its own default port"
    assert env["JWT_SECRET"] != "real-looking-secret" and len(env["JWT_SECRET"]) >= 32 and env["NODE_ENV"] == "test"
