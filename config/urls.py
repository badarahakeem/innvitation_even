from django.conf import settings
from django.contrib import admin
from django.http import Http404, HttpResponse
from django.urls import include, path
from django.views.decorators.cache import never_cache


@never_cache
def spa(request, *args, **kwargs):
    """Sert l'index.html du build Vue (routes /, /login, /scan)."""
    index = settings.FRONTEND_DIST / "index.html"
    if not index.exists():
        raise Http404("Frontend non buildé (npm run build).")
    return HttpResponse(index.read_text(encoding="utf-8"), content_type="text/html; charset=utf-8")


def healthz(request):
    return HttpResponse("ok", content_type="text/plain")


urlpatterns = [
    path("healthz", healthz),
    path(settings.ADMIN_URL, admin.site.urls),
    path("api/", include("backend.invitations.urls")),
    path("", spa),
    path("login", spa),
    path("scan", spa),
]
