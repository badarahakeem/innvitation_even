import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def attach_existing_invitations(apps, schema_editor):
    """Les invitations déjà créées sont rattachées à un événement (l'ancienne fiche si elle existe)."""
    Invitation = apps.get_model("invitations", "Invitation")
    Event = apps.get_model("invitations", "Event")
    EventSettings = apps.get_model("invitations", "EventSettings")
    if not Invitation.objects.exists():
        return
    old = EventSettings.objects.first()
    event = Event.objects.create(
        name=old.name if old else "Mon événement",
        date=old.date if old else "À définir",
        location=old.location if old else "À définir",
    )
    Invitation.objects.update(event=event)


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("invitations", "0002_eventsettings"),
    ]

    operations = [
        migrations.CreateModel(
            name="Event",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=150, verbose_name="nom")),
                ("date", models.CharField(help_text="Texte libre, ex. : Samedi 20 décembre 2026, 19h00", max_length=150, verbose_name="date et heure")),
                ("location", models.CharField(max_length=250, verbose_name="lieu")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="+", to=settings.AUTH_USER_MODEL)),
            ],
            options={"verbose_name": "événement", "verbose_name_plural": "événements", "ordering": ["-created_at"]},
        ),
        migrations.AddField(
            model_name="invitation",
            name="event",
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.CASCADE, related_name="invitations", to="invitations.event", verbose_name="événement"),
        ),
        migrations.RunPython(attach_existing_invitations, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="invitation",
            name="event",
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="invitations", to="invitations.event", verbose_name="événement"),
        ),
        migrations.AlterField(
            model_name="invitation",
            name="email",
            field=models.EmailField(max_length=254, verbose_name="e-mail"),
        ),
        migrations.AddConstraint(
            model_name="invitation",
            constraint=models.UniqueConstraint(fields=("event", "email"), name="unique_email_per_event"),
        ),
        migrations.DeleteModel(name="EventSettings"),
    ]
