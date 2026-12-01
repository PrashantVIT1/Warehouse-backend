from django.contrib.auth.models import User
from django.db import transaction

from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from rbac.models import Role, UserRole
from rbac.permissions import HasAdminRole, HasRBACPermission
from .models import UserSettings
from .serializers import (
    CustomTokenObtainPairSerializer,
    UpdateEmailSerializer,
    UpdatePasswordSerializer,
    UserSettingsSerializer,
    AdminCreateUserSerializer,
    AdminResetPasswordSerializer,
    AdminRemoveAccessSerializer,
    AdminAssignRoleSerializer,
)


class RegisterView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        return Response(
            {"detail": "Public registration is disabled. Contact an administrator."},
            status=status.HTTP_403_FORBIDDEN,
        )


class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer


class UserSettingsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        settings, _ = UserSettings.objects.get_or_create(user=request.user)
        serializer = UserSettingsSerializer(settings)
        return Response(serializer.data)

    def put(self, request: Request) -> Response:
        settings, _ = UserSettings.objects.get_or_create(user=request.user)
        serializer = UserSettingsSerializer(settings, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        return Response(serializer.data)


class UpdateEmailView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        serializer = UpdateEmailSerializer(data=request.data, context={"request": request})
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        user: User = request.user  # type: ignore[assignment]
        if not user.check_password(serializer.validated_data["password"]):
            return Response(
                {"password": ["Incorrect password."]}, status=status.HTTP_400_BAD_REQUEST
            )

        new_email = serializer.validated_data["email"]
        user.email = new_email
        user.username = new_email
        user.save()
        return Response({"detail": "Email updated."})


class UpdatePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        serializer = UpdatePasswordSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        user: User = request.user  # type: ignore[assignment]
        if not user.check_password(serializer.validated_data["current_password"]):
            return Response(
                {"current_password": ["Incorrect password."]}, status=status.HTTP_400_BAD_REQUEST
            )

        user.set_password(serializer.validated_data["new_password"])
        user.save()
        return Response({"detail": "Password updated."})


class DeleteAccountView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request: Request) -> Response:
        user: User = request.user  # type: ignore[assignment]
        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
class AdminCreateUserView(APIView):
    permission_classes = [IsAuthenticated, HasRBACPermission]
    rbac_permission = "user_create"

    def post(self, request: Request) -> Response:
        serializer = AdminCreateUserSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = serializer.save()

        return Response(
            {
                "detail": "User created successfully.",
                "user": {
                    "id": user.id,
                    "email": user.email,
                    "role": serializer.validated_data["role"],
                },
            },
            status=status.HTTP_201_CREATED,
        )
class AdminResetPasswordView(APIView):
    permission_classes = [IsAuthenticated, HasRBACPermission]
    rbac_permission = "user_password_reset"

    def post(self, request: Request) -> Response:
        serializer = AdminResetPasswordSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        email = serializer.validated_data["email"]

        try:
            target_user = User.objects.get(email__iexact=email)
        except User.DoesNotExist:
            return Response(
                {"detail": "User not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        target_user.set_password(serializer.validated_data["new_password"])
        target_user.save(update_fields=["password"])

        return Response(
            {"detail": "Password reset successfully."},
            status=status.HTTP_200_OK,
        )
class AdminRemoveAccessView(APIView):
    permission_classes = [IsAuthenticated, HasRBACPermission]
    rbac_permission = "user_access_remove"

    @transaction.atomic
    def post(self, request: Request) -> Response:
        serializer = AdminRemoveAccessSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        email = serializer.validated_data["email"]

        try:
            target_user = User.objects.select_for_update().get(
                email__iexact=email
            )
        except User.DoesNotExist:
            return Response(
                {"detail": "User not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Prevent an Admin from deactivating their own account.
        if target_user.id == request.user.id:
            return Response(
                {"detail": "You cannot remove access to your own account."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Prevent removal of the last active Admin account.
        is_admin = target_user.rbac_roles.filter(role__name="Admin").exists()

        if target_user.is_active and is_admin:
            active_admin_count = User.objects.filter(
                is_active=True,
                rbac_roles__role__name="Admin",
            ).distinct().count()

            if active_admin_count <= 1:
                return Response(
                    {"detail": "Cannot remove access from the last active Admin."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        # Idempotent: an already inactive user remains inactive.
        if not target_user.is_active:
            return Response(
                {"detail": "User access is already removed."},
                status=status.HTTP_200_OK,
            )

        target_user.is_active = False
        target_user.save(update_fields=["is_active"])

        return Response(
            {"detail": "User access removed successfully."},
            status=status.HTTP_200_OK,
        )

class AdminUserListView(APIView):
    permission_classes = [IsAuthenticated, HasAdminRole]

    def get(self, request: Request) -> Response:
        users = User.objects.prefetch_related("rbac_roles__role").order_by("id")

        data = [
            {
                "id": user.id,
                "email": user.email,
                "roles": sorted(
                    user_role.role.name
                    for user_role in user.rbac_roles.all()
                ),
                "is_active": user.is_active,
            }
            for user in users
        ]

        return Response(data)


class AdminAssignRoleView(APIView):
    permission_classes = [IsAuthenticated, HasRBACPermission]
    rbac_permission = "user_role_assign"

    @transaction.atomic
    def post(self, request: Request) -> Response:
        serializer = AdminAssignRoleSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        email = serializer.validated_data["email"]
        role_name = serializer.validated_data["role"]

        try:
            target_user = User.objects.select_for_update().get(
                email__iexact=email
            )
        except User.DoesNotExist:
            return Response(
                {"detail": "User not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Prevent modifying the role of an Admin account.
        if target_user.rbac_roles.filter(role__name="Admin").exists():
            return Response(
                {"detail": "Admin accounts cannot be reassigned through this endpoint."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            requested_role = Role.objects.get(name=role_name)
        except Role.DoesNotExist:
            return Response(
                {"detail": "Role not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Remove the existing Auditor/Technician assignment.
        target_user.rbac_roles.filter(
            role__name__in=["Auditor", "Technician"]
        ).delete()

        # Assign the requested role.
        UserRole.objects.create(
            user=target_user,
            role=requested_role,
        )

        return Response(
            {
                "detail": "User role assigned successfully.",
                "email": target_user.email,
                "role": role_name,
            },
            status=status.HTTP_200_OK,
        )