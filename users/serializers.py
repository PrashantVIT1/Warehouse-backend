from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.db import transaction


from rbac.models import Role, UserRole
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import DEFAULT_USER_PREFERENCES, UserSettings

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    email = serializers.EmailField(required=True)

    class Meta:
        model = User
        fields = ("email", "password")

    def validate_email(self, value: str) -> str:
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value.lower()

    def create(self, validated_data: dict) -> User:
        user = User.objects.create_user(
            username=validated_data["email"],
            email=validated_data["email"],
            password=validated_data["password"],
        )
        UserSettings.objects.create(user=user)
        return user


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Embeds user metadata and preferences into the JWT payload."""

    username_field = "email"

    def validate(self, attrs: dict) -> dict:
        email = attrs.get("email", "").strip().lower()
        password = attrs.get("password", "")

        # Authenticate with Django's username field.
        # Find the user by email, then authenticate using Django's username.
        try:
            email_user = User.objects.get(email__iexact=email)
            user = authenticate(
                username=email_user.username,
                password=password,
            )
        except User.DoesNotExist:
            user = None

        if user is None or not user.is_active:
            raise AuthenticationFailed(
                "No active account found with the given credentials"
            )

        self.user = user

        refresh = self.get_token(user)

        data = {
            "refresh": str(refresh),
            "access": str(refresh.access_token),
        }

        try:
            settings = self.user.settings
            preferences = settings.preferences
        except UserSettings.DoesNotExist:
            settings = UserSettings.objects.create(user=self.user)
            preferences = settings.preferences

        data["user"] = {
            "id": self.user.pk,
            "email": self.user.email,
            "preferences": preferences,
            "roles": sorted(
                self.user.rbac_roles.values_list("role__name", flat=True)
            ),
        }

        return data

    @classmethod
    def get_token(cls, user: User):  # type: ignore[override]
        token = super().get_token(user)
        token["email"] = user.email
        return token


class UserSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserSettings
        fields = ("preferences",)


class UpdateEmailSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate_email(self, value: str) -> str:
        user = self.context["request"].user
        if User.objects.exclude(pk=user.pk).filter(email=value).exists():
            raise serializers.ValidationError("This email is already in use.")
        return value.lower()


class UpdatePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)
class AdminCreateUserSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    role = serializers.ChoiceField(
        choices=["Auditor", "Technician"]
    )

    def validate_email(self, value):
        email = value.strip().lower()

        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError(
                "A user with this email already exists."
            )

        if User.objects.filter(username__iexact=email).exists():
            raise serializers.ValidationError(
                "A user with this username already exists."
            )

        return email

    def validate_password(self, value):
        validate_password(value)
        return value

    @transaction.atomic
    def create(self, validated_data):
        email = validated_data["email"]
        password = validated_data["password"]
        role_name = validated_data["role"]

        role = Role.objects.get(name=role_name)

        user = User.objects.create_user(
            username=email,
            email=email,
            password=password,
        )

        UserSettings.objects.get_or_create(user=user)

        UserRole.objects.create(
            user=user,
            role=role,
        )

        return user

class AdminResetPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()
    new_password = serializers.CharField(write_only=True)

    def validate_email(self, value):
        return value.strip().lower()

    def validate_new_password(self, value):
        validate_password(value)
        return value


class AdminAssignRoleSerializer(serializers.Serializer):
    email = serializers.EmailField()
    role = serializers.ChoiceField(
        choices=["Auditor", "Technician"]
    )

    def validate_email(self, value):
        return value.strip().lower()


class AdminRemoveAccessSerializer(serializers.Serializer):
    email = serializers.EmailField()

    def validate_email(self, value):
        return value.strip().lower()

class AdminRemoveAccessSerializer(serializers.Serializer):
    email = serializers.EmailField()

    def validate_email(self, value):
        return value.strip().lower()
