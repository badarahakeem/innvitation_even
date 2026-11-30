"""Crée le compte staff initial depuis les variables d'env (idempotent).

Utile sur un hébergeur gratuit sans accès shell :
  DJANGO_SUPERUSER_EMAIL / DJANGO_SUPERUSER_PASSWORD
"""

import os

from django.core.management.base import BaseCommand

from backend.users.models import User


class Command(BaseCommand):
    help = "Create the initial superuser from env vars if it does not exist."

    def handle(self, *args, **options):
        email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "").strip().lower()
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "")
        if not email or not password:
            self.stdout.write("bootstrap_admin: variables absentes, rien à faire.")
            return
        if User.objects.filter(email=email).exists():
            self.stdout.write("bootstrap_admin: compte déjà existant.")
            return
        User.objects.create_superuser(email=email, password=password)
        self.stdout.write(self.style.SUCCESS("bootstrap_admin: compte créé."))
