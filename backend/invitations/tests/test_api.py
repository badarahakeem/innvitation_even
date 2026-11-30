import pytest
from django.core import mail
from rest_framework.test import APIClient

from backend.invitations.models import Invitation
from backend.invitations.tokens import make_code, parse_code
from backend.users.models import User

PAYLOAD = {
    "first_name": "Awa", "last_name": "Diop", "phone": "+221 77 123 45 67",
    "email": "Awa@Example.com", "organization": "",
}


@pytest.fixture
def staff(db):
    return User.objects.create_user(email="staff@example.com", password="pw-long-enough-1", is_staff=True)


@pytest.fixture
def client(staff):
    c = APIClient()
    c.force_authenticate(staff)
    return c


def test_anonymous_cannot_use_api(db):
    c = APIClient()
    assert c.get("/api/invitations/").status_code in (401, 403)
    assert c.post("/api/checkin/", {"code": "x"}, format="json").status_code in (401, 403)


def test_non_staff_forbidden(db):
    u = User.objects.create_user(email="u@example.com", password="pw-long-enough-1")
    c = APIClient()
    c.force_authenticate(u)
    assert c.get("/api/invitations/").status_code == 403


def test_create_sends_email_with_qr(client):
    r = client.post("/api/invitations/", PAYLOAD, format="json")
    assert r.status_code == 201
    assert r.data["email"] == "awa@example.com"
    assert r.data["email_status"] == "sent"
    assert len(mail.outbox) == 1
    m = mail.outbox[0]
    assert m.to == ["awa@example.com"]
    png = [p for p in m.attachments if p.get_content_type() == "image/png"]
    assert png and png[0]["Content-ID"] == "<qrcode>"
    assert png[0].get_content().startswith(b"\x89PNG")


def test_duplicate_email_and_bad_phone_rejected(client):
    client.post("/api/invitations/", PAYLOAD, format="json")
    assert client.post("/api/invitations/", {**PAYLOAD, "email": "AWA@example.com"}, format="json").status_code == 400
    assert client.post("/api/invitations/", {**PAYLOAD, "email": "b@e.com", "phone": "abc"}, format="json").status_code == 400


def test_html_in_name_is_escaped_in_email(client):
    client.post("/api/invitations/", {**PAYLOAD, "first_name": "<script>x</script>"}, format="json")
    html = mail.outbox[0].alternatives[0][0]
    assert "<script>x</script>" not in html


def test_checkin_flow(client):
    inv_id = client.post("/api/invitations/", PAYLOAD, format="json").data["id"]
    code = make_code(inv_id)
    r1 = client.post("/api/checkin/", {"code": code}, format="json")
    assert r1.data["result"] == "valid" and r1.data["guest"]["name"] == "Awa Diop"
    r2 = client.post("/api/checkin/", {"code": code}, format="json")
    assert r2.data["result"] == "already_used"


def test_checkin_rejects_forged_codes(client):
    inv_id = client.post("/api/invitations/", PAYLOAD, format="json").data["id"]
    good = make_code(inv_id)
    for bad in ["garbage", str(inv_id), good[:-1] + ("A" if good[-1] != "A" else "B"), f"{inv_id}:forged"]:
        assert client.post("/api/checkin/", {"code": bad}, format="json").data["result"] == "invalid"
    assert Invitation.objects.get(pk=inv_id).checked_in_at is None
    assert parse_code(good) is not None


def test_login_requires_staff_and_csrf(db):
    User.objects.create_user(email="u@example.com", password="pw-long-enough-1")
    User.objects.create_user(email="s@example.com", password="pw-long-enough-1", is_staff=True)
    c = APIClient(enforce_csrf_checks=True)
    assert c.post("/api/auth/login/", {"email": "s@example.com", "password": "pw-long-enough-1"}, format="json").status_code == 403
    token = c.get("/api/csrf/").data["csrfToken"]
    h = {"HTTP_X_CSRFTOKEN": token}
    assert c.post("/api/auth/login/", {"email": "u@example.com", "password": "pw-long-enough-1"}, format="json", **h).status_code == 400
    assert c.post("/api/auth/login/", {"email": "s@example.com", "password": "bad"}, format="json", **h).status_code == 400
    assert c.post("/api/auth/login/", {"email": "S@example.com", "password": "pw-long-enough-1"}, format="json", **h).status_code == 200
    assert c.get("/api/auth/me/").status_code == 200


def test_security_headers(db):
    r = APIClient().get("/healthz")
    assert "default-src 'self'" in r["Content-Security-Policy"]
    assert "camera=()" in r["Permissions-Policy"]


def test_email_uses_event_settings_from_db(client):
    from backend.invitations.models import EventSettings
    EventSettings.objects.create(name="Gala <b>X</b>", date="12 mai", location="Dakar")
    client.post("/api/invitations/", PAYLOAD, format="json")
    m = mail.outbox[0]
    assert "Gala" in m.subject and "Dakar" in m.body
    assert "<b>X</b>" not in m.alternatives[0][0]
