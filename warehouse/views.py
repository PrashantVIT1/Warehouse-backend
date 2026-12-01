from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from rbac.permissions import HasRBACPermission
from warehouse.models import WarehouseLocation, Pallet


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