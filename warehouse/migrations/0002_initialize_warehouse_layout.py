from django.db import migrations


def initialize_warehouse(apps, schema_editor):
    WarehouseLocation = apps.get_model("warehouse", "WarehouseLocation")
    Shuttle = apps.get_model("warehouse", "Shuttle")

    db_alias = schema_editor.connection.alias

    # Create the 25 warehouse cells (A1-E5)
    for row in range(1, 6):
        for column in ["A", "B", "C", "D", "E"]:
            code = f"{column}{row}"

            WarehouseLocation.objects.using(db_alias).get_or_create(
                code=code,
                defaults={
                    "row": row,
                    "column": column,
                    "is_transfer_point": code == "A1",
                },
            )

    # Create the fixed shuttle only if it doesn't already exist.
    Shuttle.objects.using(db_alias).get_or_create(
        identifier="SH-001",
        defaults={
            "status": "IDLE",
            "battery_percentage": 100,
        },
    )


class Migration(migrations.Migration):

    dependencies = [
        ("warehouse", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(
            initialize_warehouse,
            reverse_code=migrations.RunPython.noop,
        ),
    ]