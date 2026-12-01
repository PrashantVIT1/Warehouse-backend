from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework.test import APIClient

from rbac.models import Role, UserRole


class AuthRoleTests(TestCase):
    """Login response includes the user's assigned RBAC roles."""

    def setUp(self):
        self.client = APIClient()
        self.password = "TestPassword123!"

        self.admin = self._create_user_with_role(
            "role_admin", "admin@example.com", "Admin"
        )
        self.auditor = self._create_user_with_role(
            "role_auditor", "auditor@example.com", "Auditor"
        )
        self.technician = self._create_user_with_role(
            "role_technician", "technician@example.com", "Technician"
        )
        self.no_role = User.objects.create_user(
            username="no_role",
            email="norole@example.com",
            password=self.password,
        )

    def _create_user_with_role(self, username, email, role_name):
        user = User.objects.create_user(
            username=username,
            email=email,
            password=self.password,
        )
        role = Role.objects.get(name=role_name)
        UserRole.objects.create(user=user, role=role)
        return user

    def _login(self, email):
        return self.client.post(
            "/auth/token/",
            {"email": email, "password": self.password},
            format="json",
        )

    def test_login_returns_admin_role(self):
        response = self._login("admin@example.com")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["user"]["roles"], ["Admin"])

    def test_login_returns_auditor_role(self):
        response = self._login("auditor@example.com")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["user"]["roles"], ["Auditor"])

    def test_login_returns_technician_role(self):
        response = self._login("technician@example.com")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["user"]["roles"], ["Technician"])

    def test_login_returns_empty_roles_for_user_without_role(self):
        response = self._login("norole@example.com")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["user"]["roles"], [])

    def test_login_response_preserves_existing_fields(self):
        response = self._login("admin@example.com")

        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

        user = response.data["user"]
        self.assertEqual(user["id"], self.admin.id)
        self.assertEqual(user["email"], "admin@example.com")
        self.assertIn("preferences", user)


class AdminUserListTests(TestCase):
    """GET /auth/admin/users/ is restricted to Admin users."""

    URL = "/auth/admin/users/"

    def setUp(self):
        self.client = APIClient()
        self.password = "TestPassword123!"

        self.admin = self._create_user_with_role(
            "list_admin", "listadmin@example.com", "Admin"
        )
        self.auditor = self._create_user_with_role(
            "list_auditor", "listauditor@example.com", "Auditor"
        )
        self.technician = self._create_user_with_role(
            "list_technician", "listtech@example.com", "Technician"
        )

    def _create_user_with_role(self, username, email, role_name):
        user = User.objects.create_user(
            username=username,
            email=email,
            password=self.password,
        )
        role = Role.objects.get(name=role_name)
        UserRole.objects.create(user=user, role=role)
        return user

    def test_admin_can_list_users(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(self.URL)

        self.assertEqual(response.status_code, 200)
        self.assertIsInstance(response.data, list)
        self.assertGreaterEqual(len(response.data), 3)

    def test_user_list_contains_only_permitted_fields(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(self.URL)

        self.assertEqual(response.status_code, 200)

        admin_entry = next(
            entry for entry in response.data
            if entry["id"] == self.admin.id
        )

        self.assertEqual(
            set(admin_entry.keys()),
            {"id", "email", "roles", "is_active"},
        )
        self.assertEqual(admin_entry["email"], "listadmin@example.com")
        self.assertEqual(admin_entry["roles"], ["Admin"])
        self.assertTrue(admin_entry["is_active"])

    def test_auditor_cannot_list_users(self):
        self.client.force_authenticate(user=self.auditor)

        response = self.client.get(self.URL)

        self.assertEqual(response.status_code, 403)

    def test_technician_cannot_list_users(self):
        self.client.force_authenticate(user=self.technician)

        response = self.client.get(self.URL)

        self.assertEqual(response.status_code, 403)

    def test_unauthenticated_cannot_list_users(self):
        response = self.client.get(self.URL)

        self.assertIn(response.status_code, (401, 403))
