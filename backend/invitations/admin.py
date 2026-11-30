from django.contrib import admin

from .models import EventSettings, Invitation


@admin.register(Invitation)
class InvitationAdmin(admin.ModelAdmin):
    list_display = ["last_name", "first_name", "email", "organization", "email_status", "checked_in_at"]
    list_filter = ["email_status", "checked_in_at"]
    search_fields = ["first_name", "last_name", "email", "organization"]
    readonly_fields = ["id", "created_at", "email_sent_at", "checked_in_at", "checked_in_by"]


@admin.register(EventSettings)
class EventSettingsAdmin(admin.ModelAdmin):
    """Une seule fiche : on la modifie, on ne la crée/supprime pas à la main."""

    list_display = ["name", "date", "location"]

    def has_add_permission(self, request):
        return not EventSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        EventSettings.load()  # garantit l'existence de la fiche
        return super().changelist_view(request, extra_context)
