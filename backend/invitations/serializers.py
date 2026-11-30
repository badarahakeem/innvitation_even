import re

from rest_framework import serializers

from .models import Invitation

PHONE_RE = re.compile(r"^\+?[0-9][0-9 .()-]{5,24}$")


class InvitationSerializer(serializers.ModelSerializer):
    checked_in_by = serializers.SerializerMethodField()

    class Meta:
        model = Invitation
        fields = [
            "id", "first_name", "last_name", "phone", "email", "organization",
            "email_status", "email_sent_at", "checked_in_at", "checked_in_by", "created_at",
        ]
        read_only_fields = ["id", "email_status", "email_sent_at", "checked_in_at", "checked_in_by", "created_at"]
        extra_kwargs = {"organization": {"required": False, "allow_blank": True}}

    def get_checked_in_by(self, obj):
        return obj.checked_in_by.email if obj.checked_in_by_id else None

    def validate_email(self, value):
        value = value.strip().lower()
        if Invitation.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("Cette personne a déjà été invitée.")
        return value

    def validate_phone(self, value):
        value = value.strip()
        if not PHONE_RE.match(value):
            raise serializers.ValidationError("Numéro de téléphone invalide.")
        return value

    def validate_first_name(self, value):
        return value.strip()

    def validate_last_name(self, value):
        return value.strip()

    def validate_organization(self, value):
        return value.strip()


class CheckinSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=200)


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(max_length=128, trim_whitespace=False)
