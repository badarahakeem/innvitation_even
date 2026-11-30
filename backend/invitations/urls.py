from django.urls import path

from . import views

urlpatterns = [
    path("csrf/", views.CsrfView.as_view()),
    path("auth/login/", views.LoginView.as_view()),
    path("auth/logout/", views.LogoutView.as_view()),
    path("auth/me/", views.MeView.as_view()),
    path("events/", views.EventListCreateView.as_view()),
    path("invitations/", views.InvitationListCreateView.as_view()),
    path("invitations/<uuid:pk>/", views.InvitationDetailView.as_view()),
    path("invitations/<uuid:pk>/resend/", views.ResendView.as_view()),
    path("checkin/", views.CheckinView.as_view()),
]
