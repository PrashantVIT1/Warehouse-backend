from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from rbac.permissions import HasRBACPermission
from warehouse.models import (
    WarehouseLocation,
    Pallet,
    Shuttle,
    OccupancySnapshot,
)

from django.shortcuts import get_object_or_404

class WarehouseMapView(APIView):
    permission_classes = [IsAuthenticated, HasRBACPermission]
    rbac_permission = "warehouse_map_view"

    def get(self, request):
        locations = WarehouseLocation.objects.all()

        pallets = Pallet.objects.filter(
            status=Pallet.Status.IN_STOCK,
            location__isnull=False,
        ).select_related("location")

        pallet_by_location = {
            pallet.location_id: pallet
            for pallet in pallets
        }

        map_data = []

        for location in locations:
            pallet = pallet_by_location.get(location.id)

            map_data.append({
                "code": location.code,
                "row": location.row,
                "column": location.column,
                "is_transfer_point": location.is_transfer_point,
                "is_occupied": pallet is not None,
                "status": "OCCUPIED" if pallet else "FREE",
                "pallet": (
                    {
                        "id": pallet.id,
                        "pallet_number": pallet.pallet_number,
                        "barcode": pallet.barcode,
                        "product_name": pallet.product_name,
                        "quantity": pallet.quantity,
                    }
                    if pallet else None
                ),
            })

        return Response({
            "warehouse": {
                "rows": 5,
                "columns": 5,
                "total_locations": 25,
                "transfer_point": "A1",
                "storage_locations": 24,
            },
            "locations": map_data,
        })
class PalletDetailsView(APIView):
    permission_classes = [IsAuthenticated, HasRBACPermission]
    rbac_permission = "pallet_details_view"

    def get(self, request, pallet_id):
        pallet = get_object_or_404(
            Pallet.objects.select_related("location"),
            id=pallet_id,
        )

        return Response({
            "id": pallet.id,
            "pallet_number": pallet.pallet_number,
            "barcode": pallet.barcode,
            "product_name": pallet.product_name,
            "quantity": pallet.quantity,
            "status": pallet.status,
            "location": (
                {
                    "code": pallet.location.code,
                    "row": pallet.location.row,
                    "column": pallet.location.column,
                    "is_transfer_point": pallet.location.is_transfer_point,
                }
                if pallet.location else None
            ),
            "created_at": pallet.created_at,
            "loaded_at": pallet.loaded_at,
            "unloaded_at": pallet.unloaded_at,
        })
class ShuttleStatusView(APIView):
    permission_classes = [IsAuthenticated, HasRBACPermission]
    rbac_permission = "shuttle_status_view"

    def get(self, request):
        shuttle = Shuttle.objects.first()

        if shuttle is None:
            return Response(
                {"detail": "No shuttle found."},
                status=404,
            )

        return Response({
            "identifier": shuttle.identifier,
            "status": shuttle.status,
            "battery_percentage": shuttle.battery_percentage,
            "updated_at": shuttle.updated_at,
        })

class DashboardStatsView(APIView):
    permission_classes = [IsAuthenticated, HasRBACPermission]
    rbac_permission = "dashboard_stats_view"

    def get(self, request):
        total_locations = WarehouseLocation.objects.filter(
            is_transfer_point=False
        ).count()

        occupied_locations = (
            Pallet.objects.filter(
                status=Pallet.Status.IN_STOCK,
                location__isnull=False,
                location__is_transfer_point=False,
            )
            .values("location_id")
            .distinct()
            .count()
        )

        free_locations = total_locations - occupied_locations

        occupancy_percentage = (
            round((occupied_locations / total_locations) * 100, 2)
            if total_locations > 0
            else 0
        )

        in_stock_pallets = Pallet.objects.filter(
            status=Pallet.Status.IN_STOCK
        ).count()

        return Response({
            "total_storage_locations": total_locations,
            "occupied_locations": occupied_locations,
            "free_locations": free_locations,
            "occupancy_percentage": occupancy_percentage,
            "in_stock_pallets": in_stock_pallets,
        })

class OccupancyHistoryView(APIView):
    permission_classes = [IsAuthenticated, HasRBACPermission]
    rbac_permission = "occupancy_history_view"

    def get(self, request):
        snapshots = OccupancySnapshot.objects.all()

        history = []

        for snapshot in snapshots:
            occupancy_percentage = (
                round(
                    (snapshot.occupied_locations / 24) * 100,
                    2,
                    )
            )

            history.append({
                "date": snapshot.date,
                "occupied_locations": snapshot.occupied_locations,
                "free_locations": snapshot.free_locations,
                "occupancy_percentage": occupancy_percentage,
            })

        return Response({
            "total_storage_locations": 24,
            "history": history,
        })