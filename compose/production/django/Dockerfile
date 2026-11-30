# ---- 1) build du frontend Vue --------------------------------------------
FROM node:22-alpine AS frontend
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ---- 2) dépendances Python -----------------------------------------------
FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim AS python-build
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=0
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

# ---- 3) image finale (utilisateur non-root) ------------------------------
FROM python:3.13-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    PATH="/app/.venv/bin:$PATH" \
    DJANGO_SETTINGS_MODULE=config.settings.production
RUN addgroup --system django && adduser --system --ingroup django --home /home/django django
WORKDIR /app
COPY --from=python-build --chown=django:django /app/.venv /app/.venv
COPY --chown=django:django manage.py ./
COPY --chown=django:django config ./config
COPY --chown=django:django backend ./backend
COPY --from=frontend --chown=django:django /frontend/dist ./frontend/dist
COPY --chown=django:django compose/production/django/start /start
RUN chmod +x /start && mkdir -p /app/staticfiles && chown django:django /app/staticfiles
USER django
# collectstatic à la construction (clé factice, non conservée)
RUN DJANGO_SECRET_KEY=build DJANGO_ALLOWED_HOSTS=build DATABASE_URL=sqlite:////tmp/build.db python manage.py collectstatic --noinput
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request,os;urllib.request.urlopen('http://127.0.0.1:%s/healthz'%os.environ.get('PORT','8000'))" || exit 1
CMD ["/start"]
