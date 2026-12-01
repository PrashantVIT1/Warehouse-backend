from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from warehouse.models import (
    WarehouseLocation,
    Pallet,
    Shuttle,
    OccupancySnapshot,
)


class Command(BaseCommand):
    help = "Initialize warehouse locations, demo pallets, shuttle, and occupancy history."

    def handle(self, *args, **options):
        self.stdout.write("Initializing warehouse data...")

        # --------------------------------------------------
        # 1. Create the 25 warehouse locations (A1-E5)
        # --------------------------------------------------
        for row in range(1, 6):
            for column in ["A", "B", "C", "D", "E"]:
                code = f"{column}{row}"

                WarehouseLocation.objects.update_or_create(
                    code=code,
                    defaults={
                        "row": row,
                        "column": column,
                        "is_transfer_point": code == "A1",
                    },
                )

        self.stdout.write(self.style.SUCCESS("25 locations created/verified."))

        # --------------------------------------------------
        # 2. Create the shuttle
        # --------------------------------------------------
        Shuttle.objects.update_or_create(
            identifier="SH-001",
            defaults={
                "status": Shuttle.Status.IDLE,
                "battery_percentage": 100,
            },
        )

        self.stdout.write(self.style.SUCCESS("Shuttle SH-001 created/verified."))

        # --------------------------------------------------
        # 3. Create demo pallets
        # --------------------------------------------------
        demo_pallets = [
            {
                "pallet_number": "PAL-1001",
                "barcode": "BC-1001",
                "product_name": "Steel Components",
                "quantity": 120,
                "location": "B1",
            },
            {
                "pallet_number": "PAL-1002",
                "barcode": "BC-1002",
                "product_name": "Electronic Modules",
                "quantity": 80,
                "location": "C2",
            },
            {
                "pallet_number": "PAL-1003",
                "barcode": "BC-1003",
                "product_name": "Plastic Assemblies",
                "quantity": 200,
                "location": "D3",
            },
            {
                "pallet_number": "PAL-1004",
                "barcode": "BC-1004",
                "product_name": "Automotive Parts",
                "quantity": 65,
                "location": "E4",
            },
            {
                "pallet_number": "PAL-1005",
                "barcode": "BC-1005",
                "product_name": "Packaging Materials",
                "quantity": 150,
                "location": "B5",
            },
        ]

        created_pallets = 0

        for data in demo_pallets:
            location = WarehouseLocation.objects.get(code=data["location"])

            # Do not overwrite pallets that already exist.
            # This prevents rerunning the command from changing
            # existing warehouse operations.
            if Pallet.objects.filter(
                    pallet_number=data["pallet_number"]
            ).exists():
                continue

            if Pallet.objects.filter(barcode=data["barcode"]).exists():
                continue

            if Pallet.objects.filter(location=location).exists():
                self.stdout.write(
                    self.style.WARNING(
                        f"Skipping {data['pallet_number']}: "
                        f"{location.code} is already occupied."
                    )
                )
                continue

            Pallet.objects.create(
                pallet_number=data["pallet_number"],
                barcode=data["barcode"],
                product_name=data["product_name"],
                quantity=data["quantity"],
                location=location,
                status=Pallet.Status.IN_STOCK,
                loaded_at=timezone.now(),
            )

            created_pallets += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"{created_pallets} demo pallets added."
            )
        )

        # --------------------------------------------------
        # 4. Create reproducible 7-day occupancy history
        # --------------------------------------------------
        today = timezone.localdate()

        # Fixed demo values; today represents 5 occupied locations.
        occupancy_values = [3, 4, 6, 5, 7, 4, 5]

        for index, occupied in enumerate(occupancy_values):
            snapshot_date = today - timedelta(days=6 - index)

            OccupancySnapshot.objects.update_or_create(
                date=snapshot_date,
                defaults={
                    "occupied_locations": occupied,
                    "free_locations": 24 - occupied,
                },
            )

        self.stdout.write(
            self.style.SUCCESS("7 days of occupancy history created/verified.")
        )

        # --------------------------------------------------
        # 5. Final summary
        # --------------------------------------------------
        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS("Warehouse seed completed!"))
        self.stdout.write(f"Total locations: {WarehouseLocation.objects.count()}")
        self.stdout.write(f"Transfer points: {WarehouseLocation.objects.filter(is_transfer_point=True).count()}")
        self.stdout.write(f"Storage locations: {WarehouseLocation.objects.filter(is_transfer_point=False).count()}")
        self.stdout.write(f"Currently occupied: {Pallet.objects.filter(status=Pallet.Status.IN_STOCK, location__isnull=False).count()}")
        self.stdout.write(f"Shuttles: {Shuttle.objects.count()}")
        self.stdout.write(f"Occupancy snapshots: {OccupancySnapshot.objects.count()}")