from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("invitations", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="EventSettings",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=150, verbose_name="nom de l'événement")),
                ("date", models.CharField(help_text="Texte libre, ex. : Samedi 20 décembre 2026, 19h00", max_length=150, verbose_name="date et heure")),
                ("location", models.CharField(max_length=250, verbose_name="lieu")),
            ],
            options={"verbose_name": "événement", "verbose_name_plural": "événement"},
        ),
    ]
