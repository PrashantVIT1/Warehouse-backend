
from django.db import migrations


def seed_roles_and_permissions(apps, schema_editor):
    Role = apps.get_model("rbac", "Role")
    Permission = apps.get_model("rbac", "Permission")
    RolePermission = apps.get_model("rbac", "RolePermission")

    db_alias = schema_editor.connection.alias

    # Predefined roles
    roles_data = {
        "Admin": "Full system access and user administration",
        "Auditor": "Read-only warehouse inspection and analytics",
        "Technician": "Warehouse pallet loading and unloading operations",
    }

    # Predefined warehouse permissions
    permissions_data = {
        "warehouse_map_view": "View warehouse map",
        "pallet_details_view": "View pallet details and placement",
        "shuttle_status_view": "View shuttle status",
        "dashboard_stats_view": "View current warehouse statistics",
        "occupancy_history_view": "View historical occupancy",
        "pallet_load": "Load pallets",
        "pallet_unload": "Unload pallets",
        "user_create": "Create users",
        "user_password_reset": "Set or reset user passwords",
        "user_role_assign": "Assign user roles",
        "user_access_remove": "Remove or deactivate user access",
    }

    # Create roles
    for role_name, description in roles_data.items():
        Role.objects.using(db_alias).get_or_create(
            name=role_name,
            defaults={"description": description},
        )

    # Create permissions
    for permission_name, description in permissions_data.items():
        Permission.objects.using(db_alias).get_or_create(
            name=permission_name,
            defaults={"description": description},
        )

    # Role-permission mapping
    role_permissions = {
        "Admin": list(permissions_data.keys()),

        "Auditor": [
            "warehouse_map_view",
            "pallet_details_view",
            "shuttle_status_view",
            "dashboard_stats_view",
            "occupancy_history_view",
        ],

        "Technician": [
            "warehouse_map_view",
            "pallet_details_view",
            "shuttle_status_view",
            "pallet_load",
            "pallet_unload",
        ],
    }

    # Assign permissions to roles
    for role_name, permission_names in role_permissions.items():
        role = Role.objects.using(db_alias).get(name=role_name)

        for permission_name in permission_names:
            permission = Permission.objects.using(db_alias).get(
                name=permission_name
            )

            RolePermission.objects.using(db_alias).get_or_create(
                role=role,
                permission=permission,
            )


def reverse_seed_roles_and_permissions(apps, schema_editor):
    Role = apps.get_model("rbac", "Role")
    Permission = apps.get_model("rbac", "Permission")
    RolePermission = apps.get_model("rbac", "RolePermission")

    db_alias = schema_editor.connection.alias

    # Remove only the predefined mappings and data created by this migration
    predefined_role_names = ["Admin", "Auditor", "Technician"]
    predefined_permission_names = [
        "warehouse_map_view",
        "pallet_details_view",
        "shuttle_status_view",
        "dashboard_stats_view",
        "occupancy_history_view",
        "pallet_load",
        "pallet_unload",
        "user_create",
        "user_password_reset",
        "user_role_assign",
        "user_access_remove",
    ]

    RolePermission.objects.using(db_alias).filter(
        role__name__in=predefined_role_names,
        permission__name__in=predefined_permission_names,
    ).delete()

    Role.objects.using(db_alias).filter(
        name__in=predefined_role_names
    ).delete()

    Permission.objects.using(db_alias).filter(
        name__in=predefined_permission_names
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("rbac", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(
            seed_roles_and_permissions,
            reverse_seed_roles_and_permissions,
        ),
    ]
