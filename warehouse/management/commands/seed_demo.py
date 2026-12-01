import os

from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from rbac.models import Role, UserRole
from users.models import UserSettings


class Command(BaseCommand):
    help = "Create demo users, assign roles, and seed warehouse data."

    DEMO_USERS = [
        {
            "role_name": "Admin",
            "username_env": "EVAL_ADMIN_USERNAME",
            "password_env": "EVAL_ADMIN_PASSWORD",
            "default_username": "demo_admin",
        },
        {
            "role_name": "Auditor",
            "username_env": "EVAL_AUDITOR_USERNAME",
            "password_env": "EVAL_AUDITOR_PASSWORD",
            "default_username": "demo_auditor",
        },
        {
            "role_name": "Technician",
            "username_env": "EVAL_TECHNICIAN_USERNAME",
            "password_env": "EVAL_TECHNICIAN_PASSWORD",
            "default_username": "demo_technician",
        },
    ]

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write("Creating/verifying demo users...")

        for data in self.DEMO_USERS:
            username = os.environ.get(
                data["username_env"],
                data["default_username"],
            )
            password = os.environ.get(data["password_env"])
            if not password:
                raise CommandError(
                    f"Missing required environment variable: {data['password_env']}"
                )


            role = Role.objects.get(name=data["role_name"])

            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "email": f"{username}@example.com",
                    "is_active": True,
                    "is_staff": False,
                    "is_superuser": False,
                },
            )

            user.email = f"{username}@example.com"
            user.is_active = True
            user.is_staff = False
            user.is_superuser = False
            user.set_password(password)
            user.save()

            # Demo accounts should have exactly their intended role.
            UserRole.objects.filter(user=user).exclude(role=role).delete()
            UserRole.objects.get_or_create(user=user, role=role)

            UserSettings.objects.get_or_create(user=user)

            action = "created" if created else "updated"
            self.stdout.write(
                f"  {username}: {action}, role={role.name}"
            )

        self.stdout.write("Seeding warehouse data...")
        call_command("seed_warehouse")

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS("Demo setup completed successfully.")
        )