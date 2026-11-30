import re

from rest_framework import serializers

from .models import Event, Invitation

PHONE_RE = re.compile(r"^\+?[0-9][0-9 .()-]{5,24}$")


class EventSerializer(serializers.ModelSerializer):
    invitation_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Event
        fields = ["id", "name", "date", "location", "invitation_count", "created_at"]
        read_only_fields = ["id", "created_at"]

    def validate(self, attrs):
        for k in ("name", "date", "location"):
            if k in attrs:
                attrs[k] = attrs[k].strip()
        return attrs


class InvitationSerializer(serializers.ModelSerializer):
    checked_in_by = serializers.SerializerMethodField()

    class Meta:
        model = Invitation
        fields = [
            "id", "event", "first_name", "last_name", "phone", "email", "organization",
            "email_status", "email_sent_at", "checked_in_at", "checked_in_by", "created_at",
        ]
        read_only_fields = ["id", "email_status", "email_sent_at", "checked_in_at", "checked_in_by", "created_at"]
        extra_kwargs = {"organization": {"required": False, "allow_blank": True}}

    def get_checked_in_by(self, obj):
        return obj.checked_in_by.email if obj.checked_in_by_id else None

    def validate_email(self, value):
        return value.strip().lower()

    def validate(self, attrs):
        if Invitation.objects.filter(event=attrs["event"], email__iexact=attrs["email"]).exists():
            raise serializers.ValidationError({"email": "Cette personne a déjà été invitée à cet événement."})
        return attrs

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
