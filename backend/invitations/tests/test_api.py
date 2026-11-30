import pytest
from django.core import mail
from rest_framework.test import APIClient

from backend.invitations.models import Event, Invitation
from backend.invitations.tokens import make_code, parse_code
from backend.users.models import User

PAYLOAD = {
    "event": 1, "first_name": "Awa", "last_name": "Diop", "phone": "+221 77 123 45 67",
    "email": "Awa@Example.com", "organization": "",
}


@pytest.fixture(autouse=True)
def event(db):
    return Event.objects.create(pk=1, name="Gala", date="12 mai 2026, 19h", location="Dakar")


def make_client(user):
    c = APIClient()
    c.force_authenticate(user)
    return c


@pytest.fixture
def client(db):
    """Superadmin : tous les droits."""
    return make_client(User.objects.create_superuser(email="root@example.com", password="pw-long-enough-1"))


@pytest.fixture
def creator(db):
    return make_client(User.objects.create_user(email="creator@example.com", password="pw-long-enough-1", role="creator"))


@pytest.fixture
def controller(db):
    return make_client(User.objects.create_user(email="ctrl@example.com", password="pw-long-enough-1", role="controller"))


def test_anonymous_cannot_use_api(db):
    c = APIClient()
    assert c.get("/api/invitations/").status_code in (401, 403)
    assert c.post("/api/checkin/", {"code": "x"}, format="json").status_code in (401, 403)


def test_user_without_role_forbidden(db):
    u = User.objects.create_user(email="u@example.com", password="pw-long-enough-1")
    assert make_client(u).get("/api/invitations/").status_code == 403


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


def test_login_requires_role_and_csrf(db):
    User.objects.create_user(email="u@example.com", password="pw-long-enough-1")
    User.objects.create_user(email="s@example.com", password="pw-long-enough-1", role="controller")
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


def test_email_uses_event_details(client):
    ev = Event.objects.create(name="Gala <b>X</b>", date="12 mai", location="Dakar")
    client.post("/api/invitations/", {**PAYLOAD, "event": ev.pk}, format="json")
    m = mail.outbox[0]
    assert "Gala" in m.subject and "Dakar" in m.body
    assert "<b>X</b>" not in m.alternatives[0][0]


def test_same_email_allowed_on_different_events(client):
    other = Event.objects.create(name="Autre", date="x", location="y")
    assert client.post("/api/invitations/", PAYLOAD, format="json").status_code == 201
    assert client.post("/api/invitations/", {**PAYLOAD, "event": other.pk}, format="json").status_code == 201
    assert client.post("/api/invitations/", PAYLOAD, format="json").status_code == 400


def test_event_creation_permissions(creator, controller, client):
    body = {"name": "Mariage", "date": "1er juin", "location": "Thiès"}
    assert controller.post("/api/events/", body, format="json").status_code == 403
    assert creator.post("/api/events/", body, format="json").status_code == 201
    assert client.post("/api/events/", body, format="json").status_code == 201
    assert controller.get("/api/events/").status_code == 200
    assert creator.post("/api/events/", {"name": "", "date": "x", "location": "y"}, format="json").status_code == 400


def test_list_requires_event_param(client):
    assert client.get("/api/invitations/").status_code == 400


def test_creator_can_manage_but_not_checkin(creator, client):
    r = creator.post("/api/invitations/", PAYLOAD, format="json")
    assert r.status_code == 201
    inv_id = r.data["id"]
    assert creator.get("/api/invitations/?event=1").status_code == 200
    assert creator.post(f"/api/invitations/{inv_id}/resend/").status_code == 200
    assert creator.post("/api/checkin/", {"code": make_code(inv_id)}, format="json").status_code == 403
    assert creator.delete(f"/api/invitations/{inv_id}/").status_code == 204


def test_controller_read_only_and_can_checkin(controller, client):
    inv_id = client.post("/api/invitations/", PAYLOAD, format="json").data["id"]
    assert controller.get("/api/invitations/?event=1").status_code == 200
    assert controller.post("/api/invitations/", {**PAYLOAD, "email": "n@e.com"}, format="json").status_code == 403
    assert controller.post(f"/api/invitations/{inv_id}/resend/").status_code == 403
    assert controller.delete(f"/api/invitations/{inv_id}/").status_code == 403
    r = controller.post("/api/checkin/", {"code": make_code(inv_id)}, format="json")
    assert r.status_code == 200 and r.data["result"] == "valid"


def test_me_exposes_permissions(creator, controller, client):
    assert creator.get("/api/auth/me/").data["can_manage"] is True
    assert controller.get("/api/auth/me/").data == {
        "email": "ctrl@example.com", "role": "controller", "can_manage": False, "can_checkin": True,
    }
    assert client.get("/api/auth/me/").data["role"] == "superadmin"
