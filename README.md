# Invitation Event

Saisie d'un invité (prénom, nom, téléphone, e-mail, organisation optionnelle) → e-mail avec **QR code unique et signé** → validation à l'entrée via l'API `POST /api/checkin/` (futur app mobile), qui valide **une seule fois**.

Stack : Django 6 (structure cookiecutter-django) + DRF · Vue 3 (Vite) · Postgres · Docker.

## Lancer en local (Docker)
```bash
cp .env.example .env      # puis adapter si besoin
docker compose up --build
```
- App : http://localhost:8000 (compte = `DJANGO_SUPERUSER_*` du `.env`)
- E-mails de test (Mailpit) : http://localhost:8025

Dev sans Docker : `uv sync && uv run python manage.py migrate && uv run python manage.py runserver` + `cd frontend && npm i && npm run dev`.
Tests : `uv run pytest`.

## Sécurité
- QR = `uuid:signature HMAC` (clé `DJANGO_SECRET_KEY`) : infalsifiable, aucun secret stocké en base.
- Validation **atomique** (`UPDATE … WHERE checked_in_at IS NULL`) : deux scans simultanés → un seul passe.
- API réservée au staff (session + CSRF), login limité (10/min), scan limité (120/min), mots de passe Argon2.
- HTTPS forcé + HSTS, cookies `Secure/HttpOnly/SameSite`, CSP stricte, `Permissions-Policy`, conteneur non-root.
- Admin Django sur une URL secrète (`DJANGO_ADMIN_URL`). Pas d'inscription publique : les comptes staff sont créés par vous.
- ⚠️ Changer `DJANGO_SECRET_KEY` invalide tous les QR déjà envoyés.

## Déploiement gratuit (≈300 invités)
1. **Base** : créer un projet gratuit sur [Neon](https://neon.tech) → copier la chaîne `DATABASE_URL`.
2. **E-mails** : compte gratuit [Brevo](https://brevo.com) (300 mails/jour) → SMTP (login + clé SMTP), valider l'adresse expéditeur.
3. **App** : pousser le dépôt sur GitHub → Render → *New → Blueprint* (lit `render.yaml`) → renseigner les variables `sync: false`.
   Adapter `DJANGO_ALLOWED_HOSTS` / `DJANGO_CSRF_TRUSTED_ORIGINS` à l'URL réelle `*.onrender.com`.
4. Se connecter, cliquer sur **+ Créer un événement** (nom, date, lieu : repris dans chaque e-mail), puis inviter. Les comptes *Créateur* / *Contrôleur* se créent dans l'admin Django (`/<DJANGO_ADMIN_URL>` → Utilisateurs).
5. Se connecter sur `https://<app>.onrender.com`, inviter, 

Limites du gratuit : Render endort l'app après 15 min d'inactivité (réveil ≈ 30-60 s) → ouvrez-la 5 min avant l'événement. Brevo plafonne à 300 mails/jour : étalez sur 2 jours si besoin.
