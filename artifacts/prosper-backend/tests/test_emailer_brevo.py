"""Brevo is used when only BREVO_API_KEY is set, and the sender 'Name <address>' is split the way Brevo wants it."""
import httpx
import pytest

from core import emailer


@pytest.fixture(autouse=True)
def only_brevo(monkeypatch):
    for k in ("RESEND_API_KEY", "SENDGRID_API_KEY", "SMTP_HOST"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("BREVO_API_KEY", "xkeysib-test")
    monkeypatch.setattr(emailer, "FROM_EMAIL", "Prosper <me@example.com>")
    monkeypatch.setattr(emailer, "SUPPORT_EMAIL", "help@example.com")


def test_send_email_uses_brevo(monkeypatch):
    seen = {}

    def fake_post(url, headers=None, json=None, timeout=None):
        seen.update(url=url, headers=headers, body=json)
        return httpx.Response(201, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "post", fake_post)
    assert emailer.send_email("buyer@example.com", "Your PIN", "<b>x</b>", "x") == "brevo"
    assert seen["url"] == "https://api.brevo.com/v3/smtp/email"
    assert seen["headers"]["api-key"] == "xkeysib-test"
    assert seen["body"]["sender"] == {"email": "me@example.com", "name": "Prosper"}
    assert seen["body"]["to"] == [{"email": "buyer@example.com"}]


def test_brevo_error_raises(monkeypatch):
    monkeypatch.setattr(httpx, "post", lambda url, **k: httpx.Response(401, request=httpx.Request("POST", url)))
    with pytest.raises(httpx.HTTPStatusError):
        emailer.send_email("buyer@example.com", "s", "h", "t")
