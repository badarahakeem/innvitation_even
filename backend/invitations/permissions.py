from rest_framework.permissions import BasePermission


def _user(request):
    u = request.user
    return u if u is not None and u.is_authenticated else None


class CanViewInvitations(BasePermission):
    """Créateur, contrôleur ou superadmin."""

    def has_permission(self, request, view):
        u = _user(request)
        return bool(u and u.can_view_invitations)


class CanManageInvitations(BasePermission):
    """Créateur ou superadmin : créer / renvoyer / supprimer."""

    def has_permission(self, request, view):
        u = _user(request)
        return bool(u and u.can_manage_invitations)


class CanCheckin(BasePermission):
    """Contrôleur ou superadmin : valider les entrées."""

    def has_permission(self, request, view):
        u = _user(request)
        return bool(u and u.can_checkin)
