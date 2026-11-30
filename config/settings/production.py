from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403
from .base import DATABASES
from .base import env

DEBUG = False
if not env("DATABASE_URL", default=""):
    raise ImproperlyConfigured("Définissez DATABASE_URL (chaîne Postgres Neon).")
SECRET_KEY = env("DJANGO_SECRET_KEY")
# Render fournit RENDER_EXTERNAL_HOSTNAME (ex. mon-app.onrender.com) : utilisé par défaut.
_render_host = env("RENDER_EXTERNAL_HOSTNAME", default="")
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=[_render_host] if _render_host else [])
if not ALLOWED_HOSTS:
    raise ImproperlyConfigured("Définissez DJANGO_ALLOWED_HOSTS (ex. mon-app.onrender.com).")
if _render_host and not CSRF_TRUSTED_ORIGINS:  # noqa: F405
    CSRF_TRUSTED_ORIGINS = [f"https://{_render_host}"]
DATABASES["default"]["CONN_MAX_AGE"] = 60

# HTTPS (TLS terminé par l'hébergeur) ---------------------------------------
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = env.bool("DJANGO_SECURE_SSL_REDIRECT", default=True)
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_NAME = "__Secure-sessionid"
CSRF_COOKIE_SECURE = True
CSRF_COOKIE_NAME = "__Secure-csrftoken"
SECURE_HSTS_SECONDS = env.int("DJANGO_HSTS_SECONDS", default=31536000)
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = False

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
