"""Shared fixtures: an isolated Services bundle per test."""
import sys
from pathlib import Path

import pytest

THRIEVE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(THRIEVE_ROOT))

from thrive.config import Settings          # noqa: E402
from thrive.services import Services        # noqa: E402


@pytest.fixture()
def settings(tmp_path):
    s = Settings(
        data_dir=tmp_path / "data",
        bootstrap_admin_token="test-admin-token",
    )
    # keep the suite offline/deterministic: live web research and
    # outbound webhooks are exercised by manual server smoke runs
    s.web_research_enabled = False
    s.notify_webhook_url = ""
    s.ensure_dirs()
    return s


@pytest.fixture()
def svc(settings, tmp_path):
    s = Services(settings)
    admin = s.operators.bootstrap()
    s.seed_demo_corpus()
    s._admin_token = admin.get("_token") or "test-admin-token"
    yield s
    s.store.close()


@pytest.fixture()
def admin_op(svc):
    return svc.store.one(
        "SELECT * FROM operators WHERE role='admin' AND name='root'")


@pytest.fixture()
def client(svc):
    """HTTP client against the real app, pre-authed as root admin."""
    from fastapi.testclient import TestClient
    from thrive.api.app import create_app
    app = create_app(settings=svc.settings, services=svc)
    with TestClient(app) as c:
        r = c.post("/auth/login", headers={
            "X-Admin-Token": app.state.admin_token})
        c.headers["Authorization"] = "Bearer " + r.json()["token"]
        yield c
