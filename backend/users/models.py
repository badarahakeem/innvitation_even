
from typing import ClassVar

from django.contrib.auth.models import AbstractUser
from django.db.models import CharField
from django.db.models import EmailField
from django.db.models import TextChoices
from django.utils.translation import gettext_lazy as _

from .managers import UserManager


class User(AbstractUser):
    class Role(TextChoices):
        CREATOR = "creator", "Créateur"
        CONTROLLER = "controller", "Contrôleur"

    """
    Default custom user model for Invitation Event.
    If adding fields that need to be filled at user signup,
    check forms.SignupForm and forms.SocialSignupForms accordingly.
    """

    # First and last name do not cover name patterns around the globe
    name = CharField(_("Name of User"), blank=True, max_length=255)
    first_name = None  # type: ignore[assignment]
    last_name = None  # type: ignore[assignment]
    email = EmailField(_("email address"), unique=True)
    username = None  # type: ignore[assignment]

    role = CharField(
        "rôle", max_length=12, choices=Role, blank=True,
        help_text="Créateur : crée/renvoie/supprime les invitations. Contrôleur : consulte la liste et valide les entrées. Un superadmin a tous les droits.",
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects: ClassVar[UserManager] = UserManager()

    # --- Droits applicatifs (le superadmin a tout) ---
    @property
    def can_view_invitations(self) -> bool:
        return self.is_active and (self.is_superuser or self.role in (self.Role.CREATOR, self.Role.CONTROLLER))

    @property
    def can_manage_invitations(self) -> bool:
        """Créer, renvoyer, supprimer."""
        return self.is_active and (self.is_superuser or self.role == self.Role.CREATOR)

    @property
    def can_checkin(self) -> bool:
        return self.is_active and (self.is_superuser or self.role == self.Role.CONTROLLER)
