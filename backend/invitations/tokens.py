"""Code QR = UUID + signature HMAC (SECRET_KEY).

Impossible à deviner ou à fabriquer sans la clé serveur ; rien de secret n'est
stocké en base (le code peut être régénéré pour renvoyer l'e-mail).
"""

import uuid

from django.core import signing

_signer = signing.Signer(salt="invitation-qr-v1")


def make_code(invitation_id) -> str:
    return _signer.sign(str(invitation_id))


def parse_code(code: str):
    """Retourne l'UUID si la signature est valide, sinon None."""
    if not isinstance(code, str) or len(code) > 200:
        return None
    try:
        return uuid.UUID(_signer.unsign(code.strip()))
    except (signing.BadSignature, ValueError):
        return None
