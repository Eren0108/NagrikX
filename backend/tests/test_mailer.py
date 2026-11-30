import base64
import json
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from services import mailer


class _DummySMTP:
    sent_messages = []

    def __init__(self, host, port, timeout=15):
        self.host = host
        self.port = port

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def ehlo(self):
        pass

    def starttls(self):
        pass

    def login(self, user, password):
        self.user = user

    def send_message(self, msg):
        self.__class__.sent_messages.append(msg)


def _sample_complaint(image_url=None):
    return {
        "id": "11111111-2222-3333-4444-555555abcdef",
        "title": "Pothole near Bank More",
        "category": "Road Damage",
        "severity": "High",
        "description": "Large crater causing traffic slowdowns.",
        "lat": 23.7885,
        "lng": 86.4188,
        "user_email": "citizen@nagrikx.test",
        "created_at": "2026-11-30T00:00:00Z",
        "ai_prediction": None,
        "image_url": image_url,
    }


def test_mailer_attaches_report_json_and_photo(monkeypatch):
    _DummySMTP.sent_messages = []

    monkeypatch.setenv("EMAIL_TEST_MODE", "true")
    monkeypatch.setenv("TEST_RECIPIENT", "inbox@nagrikx.test")
    monkeypatch.setenv("SMTP_HOST", "smtp.example.com")
    monkeypatch.setenv("SMTP_PORT", "587")
    monkeypatch.setenv("SMTP_USER", "bot@nagrikx.test")
    monkeypatch.setenv("SMTP_PASS", "super-secret-pass")
    monkeypatch.setattr(mailer.smtplib, "SMTP", _DummySMTP)

    class _FakeImgResp:
        content = b"\x89PNG\r\n\x1a\nFAKEPNG"
        headers = {"content-type": "image/png"}

        def raise_for_status(self):
            pass

    monkeypatch.setattr(mailer.httpx, "get", lambda url, timeout=10.0: _FakeImgResp())

    result = mailer.send_complaint_email(
        _sample_complaint(image_url="https://example.supabase.co/storage/v1/object/public/Complaint-image/abc.png")
    )

    assert result["state"] == "sent"
    assert result["department"] == "Public Works Dept (Roads)"
    assert result["to"] == "inbox@nagrikx.test"
    assert result["test_mode"] is True
    assert result["error"] is None
    assert len(_DummySMTP.sent_messages) == 1

    msg = _DummySMTP.sent_messages[0]
    assert msg["Subject"] == "[NagrikX #abcdef] Road Damage - High severity"
    assert msg["To"] == "inbox@nagrikx.test"

    attachments = list(msg.iter_attachments())
    filenames = [a.get_filename() for a in attachments]
    assert "report.json" in filenames
    assert "complaint-abcdef.png" in filenames

    report_part = next(a for a in attachments if a.get_filename() == "report.json")
    parsed = json.loads(report_part.get_payload(decode=True).decode("utf-8"))
    assert parsed["id"] == "11111111-2222-3333-4444-555555abcdef"
    assert parsed["google_maps_url"] == "https://www.google.com/maps?q=23.7885,86.4188"


def test_mailer_returns_failed_dict_on_smtp_error_without_secret(monkeypatch):
    monkeypatch.setenv("EMAIL_TEST_MODE", "true")
    monkeypatch.setenv("TEST_RECIPIENT", "inbox@nagrikx.test")
    monkeypatch.setenv("SMTP_HOST", "smtp.example.com")
    monkeypatch.setenv("SMTP_PORT", "587")
    monkeypatch.setenv("SMTP_USER", "bot@nagrikx.test")
    monkeypatch.setenv("SMTP_PASS", "super-secret-pass")

    class _FailSMTP(_DummySMTP):
        def login(self, user, password):
            raise RuntimeError(f"Auth failed for {password}")

    monkeypatch.setattr(mailer.smtplib, "SMTP", _FailSMTP)

    result = mailer.send_complaint_email(_sample_complaint(image_url=None), attempts=2)
    assert result["state"] == "failed"
    assert result["attempts"] == 2
    assert result["error"] is not None
    assert "super-secret-pass" not in result["error"]


def test_mailer_uses_smtp_ssl_on_port_465(monkeypatch):
    _DummySMTP.sent_messages = []
    used = {}

    class _DummySSL(_DummySMTP):
        def __init__(self, host, port, timeout=20):
            super().__init__(host, port, timeout=timeout)
            used["ssl_port"] = port
            used["timeout"] = timeout

    monkeypatch.setenv("EMAIL_TEST_MODE", "true")
    monkeypatch.setenv("TEST_RECIPIENT", "inbox@nagrikx.test")
    monkeypatch.setenv("SMTP_HOST", "smtp.example.com")
    monkeypatch.setenv("SMTP_PORT", "465")
    monkeypatch.setenv("SMTP_USER", "bot@nagrikx.test")
    monkeypatch.setenv("SMTP_PASS", "super-secret-pass")
    monkeypatch.setattr(mailer.smtplib, "SMTP_SSL", _DummySSL)

    result = mailer.send_complaint_email(_sample_complaint(image_url=None))
    assert result["state"] == "sent"
    assert used == {"ssl_port": 465, "timeout": 20}
    assert len(_DummySMTP.sent_messages) == 1


def test_citizen_confirmation_email_with_test_mode_and_failure_safety(monkeypatch):
    _DummySMTP.sent_messages = []

    monkeypatch.setenv("SMTP_HOST", "smtp.example.com")
    monkeypatch.setenv("SMTP_PORT", "587")
    monkeypatch.setenv("SMTP_USER", "bot@nagrikx.test")
    monkeypatch.setenv("SMTP_PASS", "super-secret-pass")
    monkeypatch.setattr(mailer.smtplib, "SMTP", _DummySMTP)

    res_test = mailer.send_citizen_confirmation_email(
        _sample_complaint(),
        department="Public Works Dept (Roads)",
        test_mode=True,
    )
    assert res_test == {"sent": True, "error": None}
    assert len(_DummySMTP.sent_messages) == 1

    msg = _DummySMTP.sent_messages[0]
    body = msg.get_content()
    assert msg["To"] == "citizen@nagrikx.test"
    assert "Pothole near Bank More" in body
    assert "Road Damage" in body
    assert "Public Works Dept (Roads)" in body
    assert "demo test inbox" in body.lower()

    res_live = mailer.send_citizen_confirmation_email(
        _sample_complaint(),
        department="Public Works Dept (Roads)",
        test_mode=False,
    )
    assert res_live == {"sent": True, "error": None}
    assert "demo test inbox" not in _DummySMTP.sent_messages[1].get_content().lower()

    class _FailSMTP(_DummySMTP):
        def send_message(self, msg):
            raise RuntimeError("Confirmation SMTP down")

    monkeypatch.setattr(mailer.smtplib, "SMTP", _FailSMTP)
    res_fail = mailer.send_citizen_confirmation_email(
        _sample_complaint(),
        department="Public Works Dept (Roads)",
        test_mode=True,
    )
    assert res_fail["sent"] is False
    assert "Confirmation SMTP down" in res_fail["error"]


def test_resend_success_with_attachments_and_default_from(monkeypatch):
    captured = {}

    class _FakeImgResp:
        content = b"\x89PNG\r\n\x1a\nRESENDPNG"
        headers = {"content-type": "image/png"}

        def raise_for_status(self):
            pass

    class _FakeResendResp:
        status_code = 200
        text = '{"id":"email_123"}'

        def json(self):
            return {"id": "email_123"}

    def _fake_post(url, headers=None, json=None, timeout=None):
        captured["url"] = url
        captured["headers"] = headers
        captured["json"] = json
        captured["timeout"] = timeout
        return _FakeResendResp()

    monkeypatch.setenv("MAIL_PROVIDER", "resend")
    monkeypatch.setenv("RESEND_API_KEY", "re_test_secret_123")
    monkeypatch.delenv("RESEND_FROM", raising=False)
    monkeypatch.setenv("EMAIL_TEST_MODE", "true")
    monkeypatch.setenv("TEST_RECIPIENT", "inbox@nagrikx.test")
    monkeypatch.setattr(mailer.httpx, "get", lambda url, timeout=10.0: _FakeImgResp())
    monkeypatch.setattr(mailer.requests, "post", _fake_post)

    result = mailer.send_complaint_email(
        _sample_complaint(image_url="https://example.supabase.co/storage/v1/object/public/Complaint-image/abc.png")
    )

    assert result["state"] == "sent"
    assert result["department"] == "Public Works Dept (Roads)"
    assert result["to"] == "inbox@nagrikx.test"
    assert result["test_mode"] is True
    assert result["error"] is None

    assert captured["url"] == "https://api.resend.com/emails"
    assert captured["headers"]["Authorization"] == "Bearer re_test_secret_123"
    assert captured["json"]["from"] == "onboarding@resend.dev"
    assert captured["json"]["to"] == ["inbox@nagrikx.test"]

    attachments = captured["json"]["attachments"]
    assert [a["filename"] for a in attachments] == ["report.json", "complaint-abcdef.png"]

    report_att = attachments[0]
    assert report_att["content_type"] == "application/json"
    parsed_report = json.loads(base64.b64decode(report_att["content"]).decode("utf-8"))
    assert parsed_report["id"] == "11111111-2222-3333-4444-555555abcdef"

    photo_att = attachments[1]
    assert photo_att["content_type"] == "image/png"
    assert base64.b64decode(photo_att["content"]) == b"\x89PNG\r\n\x1a\nRESENDPNG"


def test_resend_403_and_request_error_scrub_api_key(monkeypatch):
    monkeypatch.setenv("MAIL_PROVIDER", "resend")
    monkeypatch.setenv("RESEND_API_KEY", "re_secret_key_xyz")
    monkeypatch.setenv("EMAIL_TEST_MODE", "true")
    monkeypatch.setenv("TEST_RECIPIENT", "inbox@nagrikx.test")

    class _ForbiddenResp:
        status_code = 403
        text = '{"message":"Forbidden for key re_secret_key_xyz"}'

        def json(self):
            return {"message": "Forbidden for key re_secret_key_xyz"}

    monkeypatch.setattr(mailer.requests, "post", lambda *args, **kwargs: _ForbiddenResp())
    res_403 = mailer.send_complaint_email(_sample_complaint(image_url=None), attempts=2)
    assert res_403["state"] == "failed"
    assert res_403["department"] == "Public Works Dept (Roads)"
    assert res_403["to"] == "inbox@nagrikx.test"
    assert res_403["sent_at"] is None
    assert res_403["attempts"] == 2
    assert res_403["test_mode"] is True
    assert "403" in res_403["error"]
    assert "re_secret_key_xyz" not in res_403["error"]

    def _boom(*args, **kwargs):
        raise requests.RequestException("Network failure with re_secret_key_xyz")

    monkeypatch.setattr(mailer.requests, "post", _boom)
    res_exc = mailer.send_complaint_email(_sample_complaint(image_url=None))
    assert res_exc["state"] == "failed"
    assert "re_secret_key_xyz" not in res_exc["error"]


def test_resend_citizen_confirmation_routing(monkeypatch):
    sent_payloads = []

    class _OkResp:
        status_code = 200
        text = '{"id":"ok"}'

        def json(self):
            return {"id": "ok"}

    def _fake_post(url, headers=None, json=None, timeout=None):
        sent_payloads.append(json)
        return _OkResp()

    monkeypatch.setenv("MAIL_PROVIDER", "resend")
    monkeypatch.setenv("RESEND_API_KEY", "re_test_secret")
    monkeypatch.setenv("RESEND_FROM", "alerts@nagrikx.in")
    monkeypatch.setenv("TEST_RECIPIENT", "demo@nagrikx.test")
    monkeypatch.setattr(mailer.requests, "post", _fake_post)

    # Test mode true -> sends to TEST_RECIPIENT and states so in body
    monkeypatch.setenv("EMAIL_TEST_MODE", "true")
    res_test = mailer.send_citizen_confirmation_email(
        _sample_complaint(),
        department="Public Works Dept (Roads)",
        test_mode=True,
    )
    assert res_test == {"sent": True, "error": None}
    assert sent_payloads[0]["from"] == "alerts@nagrikx.in"
    assert sent_payloads[0]["to"] == ["demo@nagrikx.test"]
    assert "demo@nagrikx.test" in sent_payloads[0]["text"]
    assert "instead of citizen@nagrikx.test" in sent_payloads[0]["text"]

    # Test mode false -> sends to citizen's own address
    monkeypatch.setenv("EMAIL_TEST_MODE", "false")
    res_live = mailer.send_citizen_confirmation_email(
        _sample_complaint(),
        department="Public Works Dept (Roads)",
        test_mode=False,
    )
    assert res_live == {"sent": True, "error": None}
    assert sent_payloads[1]["to"] == ["citizen@nagrikx.test"]
    assert "instead of citizen@nagrikx.test" not in sent_payloads[1]["text"]
