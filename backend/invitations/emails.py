import io
import logging
from email.message import MIMEPart

import qrcode
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils import timezone

from .models import Invitation
from .tokens import make_code

logger = logging.getLogger(__name__)


def qr_png(code: str) -> bytes:
    img = qrcode.make(code, box_size=10, border=3, error_correction=qrcode.constants.ERROR_CORRECT_M)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def send_invitation_email(inv: Invitation) -> bool:
    """Envoie l'e-mail avec le QR en image intégrée. Met à jour le statut."""
    code = make_code(inv.id)
    ctx = {
        "inv": inv,
        "event_name": settings.EVENT_NAME,
        "event_date": settings.EVENT_DATE,
        "event_location": settings.EVENT_LOCATION,
    }
    text = render_to_string("invitations/email.txt", ctx)
    html = render_to_string("invitations/email.html", ctx)  # autoescape actif

    msg = EmailMultiAlternatives(
        subject=f"Votre invitation – {settings.EVENT_NAME}",
        body=text,
        to=[inv.email],
    )
    msg.attach_alternative(html, "text/html")
    image = MIMEPart()
    image.set_content(
        qr_png(code), maintype="image", subtype="png",
        disposition="inline", filename="invitation-qr.png", cid="<qrcode>",
    )
    msg.attach(image)

    try:
        msg.send(fail_silently=False)
    except Exception:
        logger.exception("Échec d'envoi de l'invitation %s", inv.id)
        inv.email_status = Invitation.EmailStatus.FAILED
        inv.save(update_fields=["email_status"])
        return False
    inv.email_status = Invitation.EmailStatus.SENT
    inv.email_sent_at = timezone.now()
    inv.save(update_fields=["email_status", "email_sent_at"])
    return True
