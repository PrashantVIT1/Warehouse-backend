from django.urls import path, include

from .views import WarehouseMapView, PalletDetailsView, ShuttleStatusView

urlpatterns = [
    path("map/", WarehouseMapView.as_view(), name="warehouse-map"),
    path(
        "pallets/<int:pallet_id>/",
        PalletDetailsView.as_view(),
        name="pallet-details",
    ),
    path(
        "shuttle-status/",
        ShuttleStatusView.as_view(),
        name="shuttle-status",
    ),
]