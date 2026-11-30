from django.contrib.auth import authenticate, login, logout
from django.db.models import Count, Q
from django.middleware.csrf import get_token
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .emails import send_invitation_email
from .models import Event, Invitation
from .permissions import CanCheckin, CanManageInvitations, CanViewInvitations
from .serializers import CheckinSerializer, EventSerializer, InvitationSerializer, LoginSerializer
from .tokens import parse_code



def user_payload(user):
    """Infos + droits renvoyés au frontend (pour masquer ce qui n'est pas permis)."""
    return {
        "email": user.email,
        "role": "superadmin" if user.is_superuser else user.role,
        "can_manage": user.can_manage_invitations,
        "can_checkin": user.can_checkin,
    }


class CsrfView(APIView):
    """Fournit le jeton CSRF au SPA (le cookie reste HttpOnly)."""

    authentication_classes: list = []
    permission_classes = [AllowAny]

    @method_decorator(ensure_csrf_cookie)
    def get(self, request):
        return Response({"csrfToken": get_token(request)})


@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_scope = "login"

    def post(self, request):
        s = LoginSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        user = authenticate(request, username=s.validated_data["email"].lower(), password=s.validated_data["password"])
        if user is None or not user.can_view_invitations:
            return Response({"detail": "Identifiants invalides."}, status=status.HTTP_400_BAD_REQUEST)
        login(request, user)
        return Response(user_payload(user))


class LogoutView(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list = []

    @method_decorator(csrf_protect)
    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    permission_classes = [CanViewInvitations]

    def get(self, request):
        return Response(user_payload(request.user))


class EventListCreateView(APIView):
    def get_permissions(self):
        return [CanManageInvitations() if self.request.method == "POST" else CanViewInvitations()]

    def get(self, request):
        qs = Event.objects.annotate(invitation_count=Count("invitations"))
        return Response(EventSerializer(qs, many=True).data)

    def post(self, request):
        s = EventSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        event = s.save(created_by=request.user)
        return Response(EventSerializer(event).data, status=status.HTTP_201_CREATED)


class InvitationListCreateView(APIView):
    throttle_scope = "invite"

    def get_permissions(self):
        return [CanManageInvitations() if self.request.method == "POST" else CanViewInvitations()]

    def get(self, request):
        qs = Invitation.objects.select_related("checked_in_by")
        event_id = request.query_params.get("event", "")
        if not event_id.isdigit():
            return Response({"detail": "Paramètre « event » requis."}, status=status.HTTP_400_BAD_REQUEST)
        qs = qs.filter(event_id=int(event_id))
        q = request.query_params.get("q", "").strip()[:100]
        if q:
            qs = qs.filter(
                Q(first_name__icontains=q) | Q(last_name__icontains=q) | Q(email__icontains=q)
                | Q(organization__icontains=q) | Q(phone__icontains=q)
            )
        stats = Invitation.objects.filter(event_id=int(event_id)).aggregate_stats()
        return Response({"stats": stats, "results": InvitationSerializer(qs[:500], many=True).data})

    def post(self, request):
        s = InvitationSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        inv = s.save()
        send_invitation_email(inv)
        inv.refresh_from_db()
        return Response(InvitationSerializer(inv).data, status=status.HTTP_201_CREATED)


class InvitationDetailView(APIView):
    permission_classes = [CanManageInvitations]

    def delete(self, request, pk):
        deleted, _ = Invitation.objects.filter(pk=pk).delete()
        return Response(status=status.HTTP_204_NO_CONTENT if deleted else status.HTTP_404_NOT_FOUND)


class ResendView(APIView):
    permission_classes = [CanManageInvitations]
    throttle_scope = "invite"

    def post(self, request, pk):
        try:
            inv = Invitation.objects.get(pk=pk)
        except Invitation.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)
        send_invitation_email(inv)
        inv.refresh_from_db()
        return Response(InvitationSerializer(inv).data)


class CheckinView(APIView):
    """Valide un QR code ET marque l'entrée, de façon atomique (anti double scan)."""

    permission_classes = [CanCheckin]
    throttle_scope = "checkin"

    def post(self, request):
        s = CheckinSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        inv_id = parse_code(s.validated_data["code"])
        if inv_id is None:
            return Response({"result": "invalid", "detail": "QR code invalide."})

        # UPDATE conditionnel : un seul des scans simultanés peut gagner.
        won = Invitation.objects.filter(pk=inv_id, checked_in_at__isnull=True).update(
            checked_in_at=timezone.now(), checked_in_by=request.user
        )
        try:
            inv = Invitation.objects.select_related("checked_in_by", "event").get(pk=inv_id)
        except Invitation.DoesNotExist:
            return Response({"result": "invalid", "detail": "Invitation introuvable (supprimée ?)."})
        guest = {
            "name": inv.full_name,
            "organization": inv.organization,
            "email": inv.email,
            "event": inv.event.name,
        }
        if won:
            return Response({"result": "valid", "guest": guest})
        return Response({
            "result": "already_used",
            "detail": "Ce QR code a déjà été utilisé.",
            "guest": guest,
            "checked_in_at": inv.checked_in_at,
        })
