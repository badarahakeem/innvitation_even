from django.contrib import admin

from .models import Event, Invitation


@admin.register(Invitation)
class InvitationAdmin(admin.ModelAdmin):
    list_display = ["last_name", "first_name", "email", "event", "email_status", "checked_in_at"]
    list_filter = ["event", "email_status", "checked_in_at"]
    search_fields = ["first_name", "last_name", "email", "organization"]
    readonly_fields = ["id", "created_at", "email_sent_at", "checked_in_at", "checked_in_by"]


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ["name", "date", "location", "created_at"]
    search_fields = ["name", "location"]
