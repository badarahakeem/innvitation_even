import uuid

from django.conf import settings
from django.db import models


class InvitationQuerySet(models.QuerySet):
    def aggregate_stats(self):
        return self.aggregate(
            total=models.Count("id"),
            sent=models.Count("id", filter=models.Q(email_status="sent")),
            failed=models.Count("id", filter=models.Q(email_status="failed")),
            checked_in=models.Count("id", filter=models.Q(checked_in_at__isnull=False)),
        )


class Invitation(models.Model):
    class EmailStatus(models.TextChoices):
        PENDING = "pending", "En attente"
        SENT = "sent", "Envoyé"
        FAILED = "failed", "Échec"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    first_name = models.CharField("prénom", max_length=100)
    last_name = models.CharField("nom", max_length=100)
    phone = models.CharField("téléphone", max_length=30)
    email = models.EmailField("e-mail", unique=True)
    organization = models.CharField("organisation", max_length=150, blank=True)

    email_status = models.CharField(max_length=10, choices=EmailStatus, default=EmailStatus.PENDING)
    email_sent_at = models.DateTimeField(null=True, blank=True)

    checked_in_at = models.DateTimeField("entré le", null=True, blank=True)
    checked_in_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    objects = InvitationQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.first_name} {self.last_name} <{self.email}>"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()


class EventSettings(models.Model):
    """Infos de l'événement (une seule ligne), modifiables dans l'admin Django."""

    name = models.CharField("nom de l'événement", max_length=150)
    date = models.CharField("date et heure", max_length=150, help_text="Texte libre, ex. : Samedi 20 décembre 2026, 19h00")
    location = models.CharField("lieu", max_length=250)

    class Meta:
        verbose_name = "événement"
        verbose_name_plural = "événement"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.pk = 1  # singleton
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(
            pk=1,
            defaults={
                "name": settings.EVENT_NAME,
                "date": settings.EVENT_DATE,
                "location": settings.EVENT_LOCATION,
            },
        )
        return obj
