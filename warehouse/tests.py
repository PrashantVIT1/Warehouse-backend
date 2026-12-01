from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework.test import APIClient

from rbac.models import Role, Permission, UserRole
from warehouse.models import (
    WarehouseLocation,
    Pallet,
    Shuttle,
    OccupancySnapshot,
    WarehouseOperation,
)


class WarehouseAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()

        # Create shuttle
        self.shuttle = Shuttle.objects.get(identifier="SH-001")

        # Create a sample pallet
        self.location_b1 = WarehouseLocation.objects.get(code="B1")
        self.pallet = Pallet.objects.create(
            pallet_number="PAL-TEST-001",
            barcode="BC-TEST-001",
            product_name="Test Product",
            quantity=10,
            location=self.location_b1,
            status=Pallet.Status.IN_STOCK,
        )

        # Create test users and assign roles
        self.admin = self.create_user_with_role("test_admin", "Admin")
        self.auditor = self.create_user_with_role("test_auditor", "Auditor")
        self.technician = self.create_user_with_role(
            "test_technician", "Technician"
        )

    def create_user_with_role(self, username, role_name):
        user = User.objects.create_user(
            username=username,
            password="TestPassword123!",
        )
        role = Role.objects.get(name=role_name)
        UserRole.objects.create(user=user, role=role)
        return user

    def authenticate(self, user):
        self.client.force_authenticate(user=user)

    # --------------------------------------------------
    # Warehouse map
    # --------------------------------------------------

    def test_technician_can_view_warehouse_map(self):
        self.authenticate(self.technician)

        response = self.client.get("/api/warehouse/map/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["warehouse"]["total_locations"], 25)
        self.assertEqual(len(response.data["locations"]), 25)

        transfer_point = next(
            location
            for location in response.data["locations"]
            if location["code"] == "A1"
        )

        self.assertTrue(transfer_point["is_transfer_point"])

    def test_auditor_can_view_warehouse_map(self):
        self.authenticate(self.auditor)

        response = self.client.get("/api/warehouse/map/")

        self.assertEqual(response.status_code, 200)

    # --------------------------------------------------
    # Pallet details
    # --------------------------------------------------

    def test_auditor_can_view_pallet_details(self):
        self.authenticate(self.auditor)

        response = self.client.get(
            f"/api/warehouse/pallets/{self.pallet.id}/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["pallet_number"],
            "PAL-TEST-001",
        )
        self.assertEqual(response.data["location"]["code"], "B1")

    def test_pallet_details_returns_404_for_unknown_pallet(self):
        self.authenticate(self.technician)

        response = self.client.get("/api/warehouse/pallets/99999/")

        self.assertEqual(response.status_code, 404)

    # --------------------------------------------------
    # Pallet loading
    # --------------------------------------------------

    def test_technician_can_load_pallet(self):
        self.authenticate(self.technician)

        payload = {
            "pallet_number": "PAL-TEST-002",
            "barcode": "BC-TEST-002",
            "product_name": "New Test Product",
            "quantity": 25,
            "location_code": "C1",
        }

        response = self.client.post(
            "/api/warehouse/pallets/load/",
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        pallet = Pallet.objects.get(pallet_number="PAL-TEST-002")

        self.assertEqual(pallet.location.code, "C1")
        self.assertEqual(pallet.status, Pallet.Status.IN_STOCK)

        self.assertTrue(
            WarehouseOperation.objects.filter(
                pallet=pallet,
                operation_type=WarehouseOperation.OperationType.LOAD,
                performed_by=self.technician,
            ).exists()
        )

    def test_loading_into_transfer_point_is_rejected(self):
        self.authenticate(self.technician)

        payload = {
            "pallet_number": "PAL-TEST-003",
            "barcode": "BC-TEST-003",
            "product_name": "Test Product",
            "quantity": 5,
            "location_code": "A1",
        }

        response = self.client.post(
            "/api/warehouse/pallets/load/",
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(
            Pallet.objects.filter(
                pallet_number="PAL-TEST-003"
            ).exists()
        )

    def test_loading_into_occupied_location_is_rejected(self):
        self.authenticate(self.technician)

        payload = {
            "pallet_number": "PAL-TEST-004",
            "barcode": "BC-TEST-004",
            "product_name": "Test Product",
            "quantity": 5,
            "location_code": "B1",
        }

        response = self.client.post(
            "/api/warehouse/pallets/load/",
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_loading_into_unknown_location_returns_404(self):
        self.authenticate(self.technician)

        payload = {
            "pallet_number": "PAL-TEST-005",
            "barcode": "BC-TEST-005",
            "product_name": "Test Product",
            "quantity": 5,
            "location_code": "Z9",
        }

        response = self.client.post(
            "/api/warehouse/pallets/load/",
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, 404)

    def test_loading_with_invalid_quantity_is_rejected(self):
        self.authenticate(self.technician)

        payload = {
            "pallet_number": "PAL-TEST-006",
            "barcode": "BC-TEST-006",
            "product_name": "Test Product",
            "quantity": 0,
            "location_code": "C1",
        }

        response = self.client.post(
            "/api/warehouse/pallets/load/",
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    # --------------------------------------------------
    # Pallet unloading
    # --------------------------------------------------

    def test_technician_can_unload_pallet(self):
        self.authenticate(self.technician)

        response = self.client.post(
            "/api/warehouse/pallets/unload/",
            {"location_code": "B1"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.pallet.refresh_from_db()

        self.assertIsNone(self.pallet.location)
        self.assertEqual(self.pallet.status, Pallet.Status.UNLOADED)
        self.assertIsNotNone(self.pallet.unloaded_at)

        self.assertTrue(
            WarehouseOperation.objects.filter(
                pallet=self.pallet,
                operation_type=WarehouseOperation.OperationType.UNLOAD,
                performed_by=self.technician,
            ).exists()
        )

    def test_unloading_empty_location_is_rejected(self):
        self.authenticate(self.technician)

        response = self.client.post(
            "/api/warehouse/pallets/unload/",
            {"location_code": "C1"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_unloading_transfer_point_is_rejected(self):
        self.authenticate(self.technician)

        response = self.client.post(
            "/api/warehouse/pallets/unload/",
            {"location_code": "A1"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    # --------------------------------------------------
    # RBAC
    # --------------------------------------------------

    def test_auditor_cannot_load_pallet(self):
        self.authenticate(self.auditor)

        response = self.client.post(
            "/api/warehouse/pallets/load/",
            {
                "pallet_number": "PAL-AUDIT-001",
                "barcode": "BC-AUDIT-001",
                "product_name": "Restricted Test",
                "quantity": 1,
                "location_code": "C1",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_auditor_cannot_unload_pallet(self):
        self.authenticate(self.auditor)

        response = self.client.post(
            "/api/warehouse/pallets/unload/",
            {"location_code": "B1"},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_admin_can_view_warehouse_map(self):
        self.authenticate(self.admin)

        response = self.client.get("/api/warehouse/map/")

        self.assertEqual(response.status_code, 200)

    # --------------------------------------------------
    # Shuttle
    # --------------------------------------------------

    def test_auditor_can_view_shuttle_status(self):
        self.authenticate(self.auditor)

        response = self.client.get(
            "/api/warehouse/shuttle-status/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["identifier"], "SH-001")
        self.assertEqual(response.data["battery_percentage"], 100)

    # --------------------------------------------------
    # Dashboard
    # --------------------------------------------------

    def test_dashboard_statistics_are_correct(self):
        self.authenticate(self.auditor)

        response = self.client.get(
            "/api/warehouse/dashboard-stats/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["total_storage_locations"], 24)
        self.assertEqual(response.data["occupied_locations"], 1)
        self.assertEqual(response.data["free_locations"], 23)
        self.assertEqual(response.data["occupancy_percentage"], 4.17)
        self.assertEqual(response.data["in_stock_pallets"], 1)

    # --------------------------------------------------
    # Occupancy history
    # --------------------------------------------------

    def test_auditor_can_view_occupancy_history(self):
        self.authenticate(self.auditor)

        today = __import__("django.utils.timezone", fromlist=["localdate"]).localdate()

        OccupancySnapshot.objects.create(
            date=today,
            occupied_locations=5,
            free_locations=19,
        )

        response = self.client.get(
            "/api/warehouse/occupancy-history/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["total_storage_locations"], 24)
        self.assertEqual(len(response.data["history"]), 1)
        self.assertEqual(
            response.data["history"][0]["occupancy_percentage"],
            20.83,
        )